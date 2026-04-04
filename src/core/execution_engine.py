"""
High-Speed Execution Engine for Day Trading
Optimized for sub-second order execution in Korean markets
"""

from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import logging
import time
import uuid
from collections import deque

from ..config.daytrading_settings import daytrading_settings
from ..strategies.ha_seunghoon_intraday import IntradaySignal
from ..api.korea_investment.rest_client import KoreaInvestmentClient, OrderType, OrderSide
from ..risk.intraday_risk import IntradayRiskManager


@dataclass
class OrderResult:
    """Result of a broker order submission"""
    order_id: str
    status: str
    timestamp: datetime
    message: str = ""

class ExecutionSpeed(Enum):
    URGENT = "urgent"      # <100ms - Market orders, stop losses
    FAST = "fast"          # <300ms - Limit orders, entries
    NORMAL = "normal"      # <500ms - Regular orders
    SLOW = "slow"          # <1000ms - Non-critical orders

class OrderStatus(Enum):
    PENDING = "pending"
    SUBMITTED = "submitted"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    EXPIRED = "expired"

@dataclass
class DayTradingOrder:
    """Optimized order structure for day trading"""
    order_id: str
    stock_code: str
    stock_name: str
    side: str  # "buy", "sell"
    quantity: int
    order_type: str  # "market", "limit"
    price: Optional[float] = None
    
    # Execution tracking
    status: OrderStatus = OrderStatus.PENDING
    created_time: datetime = field(default_factory=datetime.now)
    submitted_time: Optional[datetime] = None
    filled_time: Optional[datetime] = None
    broker_order_id: Optional[str] = None  # KI API order ID
    
    # Performance metrics
    execution_latency_ms: Optional[float] = None
    slippage_bps: Optional[float] = None
    
    # Day trading specific
    signal_id: Optional[str] = None
    session_type: str = "midday"
    priority: ExecutionSpeed = ExecutionSpeed.NORMAL
    max_holding_minutes: int = 60
    
    # Risk controls
    stop_loss_price: Optional[float] = None
    profit_target_price: Optional[float] = None
    
    @property
    def age_seconds(self) -> float:
        """Age of order in seconds"""
        return (datetime.now() - self.created_time).total_seconds()
    
    @property
    def is_expired(self) -> bool:
        """Check if order has expired"""
        return self.age_seconds > (self.max_holding_minutes * 60)

@dataclass
class ExecutionMetrics:
    """Real-time execution performance metrics"""
    total_orders: int = 0
    successful_orders: int = 0
    failed_orders: int = 0
    avg_latency_ms: float = 0.0
    max_latency_ms: float = 0.0
    avg_slippage_bps: float = 0.0
    
    # Speed distribution
    urgent_orders: int = 0
    fast_orders: int = 0
    normal_orders: int = 0
    slow_orders: int = 0
    
    # Session performance
    session_start: datetime = field(default_factory=datetime.now)
    orders_per_minute: float = 0.0
    
    def update_latency(self, latency_ms: float):
        """Update latency metrics"""
        self.avg_latency_ms = (self.avg_latency_ms * self.total_orders + latency_ms) / (self.total_orders + 1)
        self.max_latency_ms = max(self.max_latency_ms, latency_ms)
    
    def update_slippage(self, slippage_bps: float):
        """Update slippage metrics"""
        if self.successful_orders > 0:
            self.avg_slippage_bps = (self.avg_slippage_bps * (self.successful_orders - 1) + slippage_bps) / self.successful_orders

class HighSpeedExecutionEngine:
    """
    High-speed execution engine optimized for Korean day trading
    Targets sub-second execution with comprehensive performance monitoring
    """
    
    def __init__(self):
        self.settings = daytrading_settings
        self.logger = logging.getLogger("daytrading.execution")
        
        # API Integration
        self.ki_client = KoreaInvestmentClient(
            app_key=self.settings.KI_APP_KEY,
            app_secret=self.settings.KI_APP_SECRET,
            account_no=self.settings.KI_ACCOUNT_NO,
            is_paper=(self.settings.KI_ACCOUNT_TYPE == "02")
        )
        self.risk_manager = IntradayRiskManager()
        
        # Order management
        self.active_orders: Dict[str, DayTradingOrder] = {}
        self.completed_orders: deque = deque(maxlen=1000)  # Keep last 1000 orders
        self.order_results: Dict[str, OrderResult] = {}  # Track KI API results
        
        # Execution queues by priority
        self.urgent_queue: asyncio.Queue = asyncio.Queue()
        self.fast_queue: asyncio.Queue = asyncio.Queue()
        self.normal_queue: asyncio.Queue = asyncio.Queue()
        self.slow_queue: asyncio.Queue = asyncio.Queue()
        
        # Performance tracking
        self.metrics = ExecutionMetrics()
        self.latency_history: deque = deque(maxlen=100)
        
        # Circuit breaker
        self.circuit_breaker_active = False
        self.circuit_breaker_until: Optional[datetime] = None
        self.consecutive_failures = 0
        
        # Rate limiting
        self.orders_this_minute = 0
        self.last_minute_reset = datetime.now()
        self.max_orders_per_minute = 60  # Conservative for day trading
        
        # Execution workers
        self.execution_workers_running = False
        
    async def initialize(self) -> bool:
        """Initialize the high-speed execution engine"""
        try:
            self.logger.info("Initializing High-Speed Execution Engine...")
            
            # Initialize Korea Investment API client
            if not await self.ki_client.initialize():
                raise Exception("Failed to initialize Korea Investment API client")
            
            # Initialize risk manager
            if not await self.risk_manager.initialize():
                raise Exception("Failed to initialize risk manager")
            
            # Verify account balance
            balance = await self.ki_client.get_account_balance()
            if balance:
                self.logger.info(f"Account balance: {balance['available_cash']:,} KRW")
            else:
                self.logger.warning("Could not retrieve account balance")
            
            # Start execution workers
            await self._start_execution_workers()
            
            # Start performance monitoring
            asyncio.create_task(self._performance_monitor())
            
            # Start circuit breaker monitor
            asyncio.create_task(self._circuit_breaker_monitor())
            
            # Start order status monitoring
            asyncio.create_task(self._monitor_order_status())
            
            self.logger.info("High-Speed Execution Engine initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize execution engine: {str(e)}", exc_info=True)
            return False
    
    async def execute_signal(self, signal: IntradaySignal) -> Optional[DayTradingOrder]:
        """
        Execute a trading signal with high-speed processing
        
        Args:
            signal: Intraday trading signal to execute
            
        Returns:
            Order object if successful, None if failed
        """
        try:
            start_time = time.time()
            
            # Pre-execution validation
            if not await self._pre_execution_checks(signal):
                return None
            
            # Create optimized order
            order = self._create_day_trading_order(signal)
            
            # Determine execution priority
            priority = self._determine_execution_priority(signal)
            order.priority = priority
            
            # Queue order for execution
            await self._queue_order(order)
            
            # Track order
            self.active_orders[order.order_id] = order
            
            # Log execution request
            request_latency = (time.time() - start_time) * 1000
            self.logger.info(
                f"Signal queued for execution: {order.order_id} - "
                f"{signal.signal_type} {signal.stock_name} - "
                f"Priority: {priority.value} - "
                f"Request latency: {request_latency:.1f}ms"
            )
            
            return order
            
        except Exception as e:
            self.logger.error(f"Failed to execute signal: {str(e)}", exc_info=True)
            return None
    
    async def _pre_execution_checks(self, signal: IntradaySignal) -> bool:
        """Fast pre-execution validation"""
        # Circuit breaker check
        if self.circuit_breaker_active:
            if datetime.now() < self.circuit_breaker_until:
                self.logger.warning("Circuit breaker active - rejecting order")
                return False
            else:
                self._reset_circuit_breaker()
        
        # Rate limiting check
        if not self._check_rate_limits():
            self.logger.warning("Rate limit exceeded - rejecting order")
            return False
        
        # Signal validity check
        if not signal.is_valid:
            self.logger.warning(f"Invalid signal - rejecting: {signal.stock_code}")
            return False
        
        # Max positions check — prevent queue overflow before broker submission
        active_buy_orders = sum(
            1 for o in self.active_orders.values() if o.side == "buy"
        )
        active_positions = self.risk_manager.current_metrics.active_positions
        if active_positions + active_buy_orders >= self.settings.MAX_POSITIONS:
            self.logger.warning(
                f"Max positions reached ({active_positions} active + {active_buy_orders} pending "
                f">= {self.settings.MAX_POSITIONS}) - rejecting order"
            )
            return False

        # Market hours check
        if not self._is_trading_hours():
            self.logger.warning("Outside trading hours - rejecting order")
            return False

        return True
    
    def _create_day_trading_order(self, signal: IntradaySignal) -> DayTradingOrder:
        """Create optimized day trading order from signal"""
        order_id = f"DT_{datetime.now().strftime('%H%M%S')}_{uuid.uuid4().hex[:8]}"
        
        # Initial quantity estimate from signal; _submit_to_broker() recalculates
        # using actual account balance via _calculate_order_quantity()
        if signal.entry_price and signal.entry_price > 0:
            estimated_value = 10_000_000 * (self.settings.POSITION_SIZE_PCT / 100)
            quantity = max(1, int(estimated_value / signal.entry_price))
        else:
            quantity = 1  # Minimum; will be recalculated in _submit_to_broker
        
        return DayTradingOrder(
            order_id=order_id,
            stock_code=signal.stock_code,
            stock_name=signal.stock_name,
            side="buy" if signal.direction == "long" else "sell",
            quantity=quantity,
            order_type="market" if signal.session.value == "opening" else "limit",
            price=signal.entry_price if signal.session.value != "opening" else None,
            signal_id=f"{signal.stock_code}_{signal.signal_time.strftime('%H%M%S')}",
            session_type=signal.session.value,
            max_holding_minutes=signal.max_holding_minutes,
            stop_loss_price=signal.stop_loss,
            profit_target_price=signal.profit_target
        )
    
    def _determine_execution_priority(self, signal: IntradaySignal) -> ExecutionSpeed:
        """Determine execution priority based on signal characteristics"""
        # Urgent: High-confidence opening breakouts
        if (signal.session.value == "opening" and 
            signal.confidence > 0.8 and 
            signal.strength > 0.8):
            return ExecutionSpeed.URGENT
        
        # Fast: Strong signals in any session
        if signal.confidence > 0.75 and signal.strength > 0.7:
            return ExecutionSpeed.FAST
        
        # Normal: Regular signals
        if signal.confidence > 0.6:
            return ExecutionSpeed.NORMAL
        
        # Slow: Lower confidence signals
        return ExecutionSpeed.SLOW
    
    async def _queue_order(self, order: DayTradingOrder):
        """Queue order based on priority"""
        if order.priority == ExecutionSpeed.URGENT:
            await self.urgent_queue.put(order)
        elif order.priority == ExecutionSpeed.FAST:
            await self.fast_queue.put(order)
        elif order.priority == ExecutionSpeed.NORMAL:
            await self.normal_queue.put(order)
        else:
            await self.slow_queue.put(order)
    
    async def _start_execution_workers(self):
        """Start prioritized execution workers"""
        self.execution_workers_running = True
        
        # Start multiple workers for each priority level
        asyncio.create_task(self._execution_worker("urgent", self.urgent_queue, 2))
        asyncio.create_task(self._execution_worker("fast", self.fast_queue, 3))
        asyncio.create_task(self._execution_worker("normal", self.normal_queue, 2))
        asyncio.create_task(self._execution_worker("slow", self.slow_queue, 1))
        
        self.logger.info("Started execution workers for all priority levels")
    
    async def _execution_worker(self, worker_name: str, queue: asyncio.Queue, worker_count: int):
        """Execution worker for specific priority queue"""
        workers = []
        
        for i in range(worker_count):
            worker_task = asyncio.create_task(
                self._process_execution_queue(f"{worker_name}_{i}", queue)
            )
            workers.append(worker_task)
        
        # Wait for all workers to complete
        await asyncio.gather(*workers)
    
    async def _process_execution_queue(self, worker_id: str, queue: asyncio.Queue):
        """Process orders from execution queue"""
        self.logger.info(f"Execution worker {worker_id} started")
        
        while self.execution_workers_running:
            try:
                # Get order from queue with timeout
                order = await asyncio.wait_for(queue.get(), timeout=1.0)
                
                # Execute order
                await self._execute_order(order, worker_id)
                
                # Mark task done
                queue.task_done()
                
            except asyncio.TimeoutError:
                # No orders in queue, continue
                continue
            except Exception as e:
                self.logger.error(f"Error in execution worker {worker_id}: {str(e)}")
                await asyncio.sleep(0.1)
    
    async def _execute_order(self, order: DayTradingOrder, worker_id: str):
        """Execute individual order with performance tracking"""
        execution_start = time.time()
        
        try:
            self.logger.info(f"[{worker_id}] Executing order: {order.order_id}")
            
            # Update order status
            order.status = OrderStatus.SUBMITTED
            order.submitted_time = datetime.now()
            
            # Simulate order execution (replace with actual broker API call)
            success = await self._submit_to_broker(order)
            
            # Calculate execution metrics
            execution_time = (time.time() - execution_start) * 1000
            order.execution_latency_ms = execution_time
            
            if success:
                order.status = OrderStatus.FILLED
                order.filled_time = datetime.now()
                
                # Update metrics
                self.metrics.successful_orders += 1
                self.metrics.update_latency(execution_time)
                
                # Track by priority
                if order.priority == ExecutionSpeed.URGENT:
                    self.metrics.urgent_orders += 1
                elif order.priority == ExecutionSpeed.FAST:
                    self.metrics.fast_orders += 1
                elif order.priority == ExecutionSpeed.NORMAL:
                    self.metrics.normal_orders += 1
                else:
                    self.metrics.slow_orders += 1
                
                self.logger.info(
                    f"[{worker_id}] Order executed successfully: {order.order_id} - "
                    f"Latency: {execution_time:.1f}ms"
                )
                
                # Reset consecutive failures
                self.consecutive_failures = 0
                
            else:
                order.status = OrderStatus.REJECTED
                self.metrics.failed_orders += 1
                self.consecutive_failures += 1
                
                self.logger.error(f"[{worker_id}] Order execution failed: {order.order_id}")
            
            # Update total metrics
            self.metrics.total_orders += 1
            self.latency_history.append(execution_time)
            
            # Move to completed orders
            self.completed_orders.append(order)
            if order.order_id in self.active_orders:
                del self.active_orders[order.order_id]
            
            # Check circuit breaker conditions
            if self.consecutive_failures >= 5:
                self._trigger_circuit_breaker()
            
        except Exception as e:
            order.status = OrderStatus.REJECTED
            self.metrics.failed_orders += 1
            self.consecutive_failures += 1
            
            self.logger.error(f"[{worker_id}] Order execution error: {order.order_id} - {str(e)}")
    
    async def _submit_to_broker(self, order: DayTradingOrder) -> bool:
        """Submit order to Korea Investment API"""
        try:
            # Pre-order risk check
            if not await self.risk_manager.validate_order(order):
                self.logger.warning(f"Order failed risk validation: {order.order_id}")
                return False
            
            # Calculate quantity based on position size and available balance
            quantity = await self._calculate_order_quantity(order)
            if quantity <= 0:
                self.logger.warning(f"Insufficient balance for order: {order.order_id}")
                return False
            
            order.quantity = quantity
            
            # Map order parameters
            side = OrderSide.BUY if order.side == "buy" else OrderSide.SELL
            order_type = OrderType.MARKET if order.order_type == "market" else OrderType.LIMIT
            price = order.price if order_type == OrderType.LIMIT else None
            
            # Submit to Korea Investment API
            response = await self.ki_client.create_order(
                symbol=order.stock_code,
                side=side,
                quantity=quantity,
                order_type=order_type,
                price=price
            )

            result = OrderResult(
                order_id=response.get("order_id", ""),
                status=response.get("status", ""),
                timestamp=response.get("timestamp", datetime.now()),
                message=response.get("message", "")
            ) if response else None

            if result and result.status == "SUBMITTED":
                # Store order result
                self.order_results[order.order_id] = result

                # Update order with broker order ID
                order.broker_order_id = result.order_id
                order.submitted_time = result.timestamp

                self.logger.info(f"Order submitted to KI API: {order.order_id} -> {result.order_id}")
                
                # If market order, assume immediate fill
                if order_type == OrderType.MARKET:
                    order.status = OrderStatus.FILLED
                    order.filled_time = datetime.now()
                
                return True
            else:
                self.logger.error(f"Order submission failed: {order.order_id}")
                return False
                
        except Exception as e:
            self.logger.error(f"Broker API error for order {order.order_id}: {str(e)}", exc_info=True)
            return False
    
    async def _calculate_order_quantity(self, order: DayTradingOrder) -> int:
        """Calculate order quantity based on position sizing rules"""
        try:
            # Get account balance
            balance = await self.ki_client.get_account_balance()
            if not balance:
                return 0
            
            available_cash = balance["available_cash"]
            
            # Calculate position size (3% of available cash)
            position_value = available_cash * (self.settings.POSITION_SIZE_PCT / 100)
            
            # Calculate quantity based on price
            if order.price and order.price > 0:
                quantity = int(position_value / order.price)
            else:
                # For market orders, get real-time price from KI API
                try:
                    price_data = await self.ki_client.get_current_price(order.stock_code)
                    current_price = price_data.get("price", 0)
                except Exception as e:
                    self.logger.warning(f"Failed to get price for {order.stock_code}: {e}")
                    current_price = 0

                if current_price <= 0:
                    self.logger.warning(f"Cannot determine price for {order.stock_code}")
                    return 0
                quantity = int(position_value / current_price)
            
            # Minimum quantity check
            if quantity < 1:
                return 0
            
            self.logger.info(
                f"Calculated quantity for {order.order_id}: {quantity} shares "
                f"(Position value: {position_value:,.0f} KRW)"
            )
            
            return quantity
            
        except Exception as e:
            self.logger.error(f"Error calculating order quantity: {str(e)}")
            return 0
    
    async def _monitor_order_status(self):
        """Monitor order status updates from Korea Investment API"""
        while True:
            try:
                # Check active orders for status updates
                for order_id, order in list(self.active_orders.items()):
                    if hasattr(order, 'broker_order_id') and order.broker_order_id:
                        # In a real implementation, we would query the order status
                        # For now, we'll simulate order completion after a delay
                        if (order.status == OrderStatus.SUBMITTED and 
                            order.submitted_time and 
                            (datetime.now() - order.submitted_time).total_seconds() > 10):
                            
                            # Simulate order fill
                            await self._handle_order_fill(order)
                
                await asyncio.sleep(5)  # Check every 5 seconds
                
            except Exception as e:
                self.logger.error(f"Error in order status monitor: {str(e)}")
                await asyncio.sleep(5)
    
    async def _handle_order_fill(self, order: DayTradingOrder):
        """Handle order fill notification"""
        try:
            order.status = OrderStatus.FILLED
            order.filled_time = datetime.now()
            
            # Calculate execution metrics
            if order.submitted_time:
                execution_time = (order.filled_time - order.submitted_time).total_seconds() * 1000
                order.execution_latency_ms = execution_time
                
                # Update metrics
                self.metrics.update_latency(execution_time)
            
            # Set up stop loss if this is an entry order
            if order.stop_loss_price and order.side == "buy":
                await self._place_stop_loss_order(order)
            
            self.logger.info(f"Order filled: {order.order_id} - {order.stock_code}")
            
            # Notify risk manager
            await self.risk_manager.on_order_filled(order)
            
        except Exception as e:
            self.logger.error(f"Error handling order fill: {str(e)}")
    
    async def _place_stop_loss_order(self, parent_order: DayTradingOrder):
        """Place stop loss order for filled position"""
        try:
            stop_order = DayTradingOrder(
                order_id=f"SL_{parent_order.order_id}",
                stock_code=parent_order.stock_code,
                stock_name=parent_order.stock_name,
                side="sell",
                quantity=parent_order.quantity,
                order_type="limit",
                price=parent_order.stop_loss_price,
                priority=ExecutionSpeed.URGENT  # Stop losses are urgent
            )
            
            # Queue stop loss order
            await self.urgent_queue.put(stop_order)
            self.active_orders[stop_order.order_id] = stop_order
            
            self.logger.info(
                f"Stop loss queued: {stop_order.order_id} at {stop_order.price} "
                f"for position {parent_order.order_id}"
            )
            
        except Exception as e:
            self.logger.error(f"Error placing stop loss: {str(e)}")
    
    def _check_rate_limits(self) -> bool:
        """Check if we can submit more orders"""
        now = datetime.now()
        
        # Reset counter if minute has passed
        if (now - self.last_minute_reset).total_seconds() >= 60:
            self.orders_this_minute = 0
            self.last_minute_reset = now
        
        if self.orders_this_minute >= self.max_orders_per_minute:
            return False
        
        self.orders_this_minute += 1
        return True
    
    def _is_trading_hours(self) -> bool:
        """Check if within Korean trading hours"""
        now = datetime.now().time()
        return self.settings.MARKET_OPEN <= now <= self.settings.POSITION_CLOSURE_TIME
    
    def _trigger_circuit_breaker(self):
        """Trigger circuit breaker to halt execution"""
        self.circuit_breaker_active = True
        self.circuit_breaker_until = datetime.now() + timedelta(minutes=5)
        
        self.logger.critical(
            f"CIRCUIT BREAKER TRIGGERED - Halting execution for 5 minutes "
            f"(Consecutive failures: {self.consecutive_failures})"
        )
    
    def _reset_circuit_breaker(self):
        """Reset circuit breaker"""
        self.circuit_breaker_active = False
        self.circuit_breaker_until = None
        self.consecutive_failures = 0
        
        self.logger.info("Circuit breaker reset - Resuming execution")
    
    async def _performance_monitor(self):
        """Monitor execution performance continuously"""
        while True:
            try:
                # Calculate orders per minute
                session_duration = (datetime.now() - self.metrics.session_start).total_seconds() / 60
                if session_duration > 0:
                    self.metrics.orders_per_minute = self.metrics.total_orders / session_duration
                
                # Log performance every 5 minutes
                if int(session_duration) % 5 == 0 and session_duration > 0:
                    self._log_performance_summary()
                
                # Check for performance degradation
                if len(self.latency_history) >= 10:
                    recent_avg_latency = sum(list(self.latency_history)[-10:]) / 10
                    if recent_avg_latency > self.settings.ALERT_THRESHOLDS["execution_latency_ms"]:
                        self.logger.warning(
                            f"Execution latency degraded: {recent_avg_latency:.1f}ms "
                            f"(threshold: {self.settings.ALERT_THRESHOLDS['execution_latency_ms']}ms)"
                        )
                
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                self.logger.error(f"Error in performance monitor: {str(e)}")
                await asyncio.sleep(60)
    
    async def _circuit_breaker_monitor(self):
        """Monitor circuit breaker conditions"""
        while True:
            try:
                if self.circuit_breaker_active and datetime.now() >= self.circuit_breaker_until:
                    self._reset_circuit_breaker()
                
                await asyncio.sleep(10)  # Check every 10 seconds
                
            except Exception as e:
                self.logger.error(f"Error in circuit breaker monitor: {str(e)}")
                await asyncio.sleep(10)
    
    def _log_performance_summary(self):
        """Log comprehensive performance summary"""
        success_rate = (self.metrics.successful_orders / max(self.metrics.total_orders, 1)) * 100
        
        self.logger.info(
            f"Execution Performance Summary:\n"
            f"  Total Orders: {self.metrics.total_orders}\n"
            f"  Success Rate: {success_rate:.1f}%\n"
            f"  Avg Latency: {self.metrics.avg_latency_ms:.1f}ms\n"
            f"  Max Latency: {self.metrics.max_latency_ms:.1f}ms\n"
            f"  Orders/Min: {self.metrics.orders_per_minute:.1f}\n"
            f"  Priority Distribution: U:{self.metrics.urgent_orders} "
            f"F:{self.metrics.fast_orders} N:{self.metrics.normal_orders} S:{self.metrics.slow_orders}\n"
            f"  Circuit Breaker: {'ACTIVE' if self.circuit_breaker_active else 'INACTIVE'}"
        )
    
    async def cancel_order(self, order_id: str, reason: str = "Manual cancellation") -> bool:
        """Cancel an active order"""
        try:
            if order_id not in self.active_orders:
                self.logger.warning(f"Order {order_id} not found in active orders")
                return False
            
            order = self.active_orders[order_id]
            
            if order.status not in [OrderStatus.PENDING, OrderStatus.SUBMITTED]:
                self.logger.warning(f"Order {order_id} cannot be cancelled (status: {order.status.value})")
                return False
            
            # Cancel with broker via KI API
            try:
                cancel_result = await self.ki_client.cancel_order(
                    order_id=order.broker_order_id or "",
                    symbol=order.stock_code,
                    quantity=order.quantity
                )
                success = cancel_result.get("status") == "CANCELLED"
            except Exception as e:
                self.logger.error(f"Broker cancel failed for {order_id}: {e}")
                success = False
            
            if success:
                order.status = OrderStatus.CANCELLED
                self.completed_orders.append(order)
                del self.active_orders[order_id]
                
                self.logger.info(f"Order cancelled: {order_id} - {reason}")
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error cancelling order {order_id}: {str(e)}")
            return False
    
    def get_execution_summary(self) -> Dict[str, Any]:
        """Get comprehensive execution summary"""
        active_orders_summary = []
        for order in self.active_orders.values():
            active_orders_summary.append({
                "order_id": order.order_id,
                "stock_code": order.stock_code,
                "side": order.side,
                "status": order.status.value,
                "priority": order.priority.value,
                "age_seconds": order.age_seconds,
                "session_type": order.session_type
            })
        
        return {
            "metrics": {
                "total_orders": self.metrics.total_orders,
                "successful_orders": self.metrics.successful_orders,
                "failed_orders": self.metrics.failed_orders,
                "success_rate_pct": (self.metrics.successful_orders / max(self.metrics.total_orders, 1)) * 100,
                "avg_latency_ms": self.metrics.avg_latency_ms,
                "max_latency_ms": self.metrics.max_latency_ms,
                "orders_per_minute": self.metrics.orders_per_minute
            },
            "priority_distribution": {
                "urgent": self.metrics.urgent_orders,
                "fast": self.metrics.fast_orders,
                "normal": self.metrics.normal_orders,
                "slow": self.metrics.slow_orders
            },
            "system_status": {
                "circuit_breaker_active": self.circuit_breaker_active,
                "consecutive_failures": self.consecutive_failures,
                "active_orders_count": len(self.active_orders),
                "queue_sizes": {
                    "urgent": self.urgent_queue.qsize(),
                    "fast": self.fast_queue.qsize(),
                    "normal": self.normal_queue.qsize(),
                    "slow": self.slow_queue.qsize()
                }
            },
            "active_orders": active_orders_summary
        }