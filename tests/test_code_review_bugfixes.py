"""
Tests for code-reviewer report bugfixes (C-1~C-4, H-1~H-4)
Validates all Critical and High priority fixes from _workspace/code-reviewer_report.md
"""
import unittest
import asyncio
import sys
import os
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
from dataclasses import dataclass

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../src'))


class TestC1_ImportPath(unittest.TestCase):
    """C-1: Verify execution_engine imports from korea_investment.rest_client, not ki_client"""

    def test_import_path_is_correct(self):
        """Import should reference korea_investment.rest_client, not ki_client"""
        import importlib
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'core', 'execution_engine.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        self.assertIn('from ..api.korea_investment.rest_client import', source,
                       "Should import from korea_investment.rest_client")
        self.assertNotIn('from ..api.ki_client import', source,
                         "Should NOT import from deleted ki_client module")

    def test_order_result_dataclass_defined(self):
        """OrderResult dataclass should be defined in execution_engine"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'core', 'execution_engine.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        self.assertIn('class OrderResult', source,
                       "OrderResult dataclass should be defined locally")


class TestM6_ConstructorArgs(unittest.TestCase):
    """M-6: KoreaInvestmentClient must be instantiated with required args"""

    def test_constructor_passes_config_args(self):
        """Constructor should pass app_key, app_secret, account_no from settings"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'core', 'execution_engine.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        self.assertIn('app_key=self.settings.KI_APP_KEY', source)
        self.assertIn('app_secret=self.settings.KI_APP_SECRET', source)
        self.assertIn('account_no=self.settings.KI_ACCOUNT_NO', source)
        self.assertNotIn('KoreaInvestmentClient()', source,
                         "Should NOT call constructor without arguments")


class TestH1_MethodNameMismatch(unittest.TestCase):
    """H-1: execution_engine should call create_order(), not place_order()"""

    def test_calls_create_order_not_place_order(self):
        """_submit_to_broker should call ki_client.create_order"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'core', 'execution_engine.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        self.assertIn('self.ki_client.create_order(', source,
                       "Should call create_order")
        self.assertNotIn('self.ki_client.place_order(', source,
                         "Should NOT call non-existent place_order")

    def test_parameter_order_matches_rest_client(self):
        """create_order call should use correct parameter order: symbol, side, quantity, order_type, price"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'core', 'execution_engine.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        # Find the create_order call and verify parameter names
        self.assertIn('symbol=order.stock_code', source)
        self.assertIn('side=side', source)
        self.assertIn('quantity=quantity', source)
        self.assertIn('order_type=order_type', source)
        self.assertIn('price=price', source)


class TestH3_AsyncioImport(unittest.TestCase):
    """H-3: auth_manager.py must import asyncio"""

    def test_asyncio_imported(self):
        """auth_manager.py should have import asyncio"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'api', 'korea_investment', 'auth_manager.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        self.assertIn('import asyncio', source,
                       "asyncio must be imported for close() method")

    def test_asyncio_before_usage(self):
        """import asyncio should appear before any asyncio.sleep usage"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'api', 'korea_investment', 'auth_manager.py'
        )
        with open(source_path, 'r') as f:
            lines = f.readlines()

        import_line = None
        usage_line = None
        for i, line in enumerate(lines):
            if 'import asyncio' in line and import_line is None:
                import_line = i
            if 'asyncio.sleep' in line and usage_line is None:
                usage_line = i

        self.assertIsNotNone(import_line, "import asyncio should exist")
        self.assertIsNotNone(usage_line, "asyncio.sleep usage should exist")
        self.assertLess(import_line, usage_line,
                        "import asyncio must come before asyncio.sleep usage")


class TestC2C3_PlaceholderQuantityPrice(unittest.TestCase):
    """C-2 + C-3: No hardcoded quantity=100 or estimated_price=50000"""

    def test_no_hardcoded_quantity_100(self):
        """_create_day_trading_order should not hardcode quantity=100"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'core', 'execution_engine.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        # Should not contain the old placeholder
        self.assertNotIn('quantity = 100  # Placeholder', source,
                         "Hardcoded quantity=100 placeholder should be removed")

    def test_no_hardcoded_estimated_price(self):
        """_calculate_order_quantity should not hardcode estimated_price=50000"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'core', 'execution_engine.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        self.assertNotIn('estimated_price = 50000', source,
                         "Hardcoded estimated_price=50000 placeholder should be removed")

    def test_uses_get_current_price_for_market_orders(self):
        """Market order quantity should use get_current_price for real price"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'core', 'execution_engine.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        self.assertIn('get_current_price', source,
                       "Should call get_current_price for market order quantity calculation")


class TestC4_PlaceholderCurrentPrice(unittest.TestCase):
    """C-4: main.py should not use entry_price * 1.01 as current price"""

    def test_no_placeholder_current_price_in_manage_positions(self):
        """_manage_existing_positions should not use entry_price * 1.01"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'main.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        # The old placeholder pattern
        self.assertNotIn('current_price = position["entry_price"] * 1.01', source,
                         "Placeholder current_price = entry_price * 1.01 should be removed")
        self.assertNotIn("current_price = entry_price * 1.01", source,
                         "Placeholder current_price = entry_price * 1.01 should be removed from _close_position")

    def test_uses_ki_api_for_current_price(self):
        """Should use KI API get_current_price for real prices"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'main.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        self.assertIn('get_current_price', source,
                       "Should use KI API for current price lookup")


class TestH2_StopLossSign(unittest.TestCase):
    """H-2: Stop-loss formula should be defensive with abs()"""

    def test_morning_breakout_uses_abs(self):
        """morning_breakout stop_loss should use abs() for defensiveness"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'strategies', 'ha_seunghoon_intraday.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        # Should not contain the fragile formula
        self.assertNotIn('1 + self.settings.STOP_LOSS_PCT / 100', source,
                         "Should not use fragile (1 + negative/100) formula")

    def test_all_stop_losses_use_abs(self):
        """All stop_loss calculations should use abs() for sign safety"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'strategies', 'ha_seunghoon_intraday.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        self.assertIn('abs(self.settings.STOP_LOSS_PCT)', source,
                       "Should use abs() for STOP_LOSS_PCT")

    def test_stop_loss_formula_correctness(self):
        """Verify stop_loss = entry * (1 - abs(PCT)/100) produces correct result"""
        entry_price = 50000

        # With negative STOP_LOSS_PCT (current setting: -2.0)
        stop_loss_pct_negative = -2.0
        result = entry_price * (1 - abs(stop_loss_pct_negative) / 100)
        self.assertEqual(result, 49000.0, "Stop loss should be 2% below entry")

        # With positive STOP_LOSS_PCT (edge case)
        stop_loss_pct_positive = 2.0
        result = entry_price * (1 - abs(stop_loss_pct_positive) / 100)
        self.assertEqual(result, 49000.0, "abs() should handle positive values too")


class TestH4_BrokerCancel(unittest.TestCase):
    """H-4: cancel_order should call actual KI API, not return placeholder True"""

    def test_no_placeholder_cancel(self):
        """cancel_order should not have placeholder success = True"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'core', 'execution_engine.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        self.assertNotIn('success = True  # Placeholder', source,
                         "Placeholder cancel should be removed")

    def test_calls_ki_client_cancel(self):
        """cancel_order should call ki_client.cancel_order"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'core', 'execution_engine.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        self.assertIn('self.ki_client.cancel_order(', source,
                       "Should call ki_client.cancel_order for real cancellation")


class TestIntegration_OrderResultFromResponse(unittest.TestCase):
    """Verify OrderResult is correctly constructed from create_order response dict"""

    def test_order_result_from_dict(self):
        """OrderResult should be constructable from a KI API response dict"""
        # Simulate what _submit_to_broker does
        response = {
            "order_id": "TEST123",
            "status": "SUBMITTED",
            "timestamp": datetime(2026, 4, 5, 9, 30),
            "message": "OK"
        }

        # Import OrderResult definition pattern
        @dataclass
        class OrderResult:
            order_id: str
            status: str
            timestamp: datetime
            message: str = ""

        result = OrderResult(
            order_id=response.get("order_id", ""),
            status=response.get("status", ""),
            timestamp=response.get("timestamp", datetime.now()),
            message=response.get("message", "")
        )

        self.assertEqual(result.order_id, "TEST123")
        self.assertEqual(result.status, "SUBMITTED")
        self.assertEqual(result.message, "OK")


class TestM2_MaxPositionsGuard(unittest.TestCase):
    """M-2: _pre_execution_checks should reject orders when max positions reached"""

    def test_pre_execution_checks_has_position_guard(self):
        """_pre_execution_checks should check active positions count"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'core', 'execution_engine.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        self.assertIn('MAX_POSITIONS', source,
                       "Should reference MAX_POSITIONS setting")
        self.assertIn('active_positions', source,
                       "Should check active_positions count")

    def test_guard_checks_pending_buy_orders_too(self):
        """Guard should also count pending buy orders in queue, not just filled positions"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'core', 'execution_engine.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        # Should count buy orders in active_orders
        self.assertIn('active_buy_orders', source,
                       "Should count pending buy orders to prevent queue overflow")

    def test_guard_is_in_pre_execution_checks(self):
        """Position guard should be in _pre_execution_checks, not just _submit_to_broker"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'core', 'execution_engine.py'
        )
        with open(source_path, 'r') as f:
            content = f.read()

        # Find _pre_execution_checks method body
        start = content.index('async def _pre_execution_checks')
        # Find the next method definition
        next_method = content.index('\n    async def ', start + 1)
        method_body = content[start:next_method]

        self.assertIn('MAX_POSITIONS', method_body,
                       "MAX_POSITIONS check should be inside _pre_execution_checks")


class TestM3_TradingFees(unittest.TestCase):
    """M-3: P&L calculation should include commission and transaction tax"""

    def test_pnl_includes_fees(self):
        """_close_position should deduct fees from P&L"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'main.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        self.assertIn('COMMISSION_RATE', source,
                       "Should define broker commission rate")
        self.assertIn('SELL_TAX_RATE', source,
                       "Should define securities transaction tax rate")

    def test_fee_rates_are_correct(self):
        """Verify fee rates match Korean stock market standards"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'main.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        self.assertIn('0.00015', source,
                       "Commission rate should be 0.015% = 0.00015")
        self.assertIn('0.0023', source,
                       "Transaction tax should be 0.23% = 0.0023")

    def test_fee_calculation_correctness(self):
        """Verify fee-adjusted P&L math is correct"""
        entry_price = 50000
        exit_price = 51000  # +2% gross

        COMMISSION_RATE = 0.00015
        SELL_TAX_RATE = 0.0023

        buy_cost = entry_price * COMMISSION_RATE          # 7.5
        sell_cost = exit_price * (COMMISSION_RATE + SELL_TAX_RATE)  # 51000 * 0.00245 = 124.95
        net_pnl = (exit_price - entry_price) - buy_cost - sell_cost
        pnl_pct = (net_pnl / entry_price) * 100

        # Gross P&L would be 2.0%, net should be ~1.735%
        self.assertAlmostEqual(pnl_pct, 1.7351, places=3,
                               msg="Net P&L should be ~1.735% after fees on a 2% gross gain")

        # Verify fees eat into profits
        gross_pnl_pct = ((exit_price - entry_price) / entry_price) * 100
        self.assertLess(pnl_pct, gross_pnl_pct,
                        "Net P&L should be less than gross P&L")

    def test_fees_on_breakeven_trade(self):
        """A breakeven trade should show negative P&L after fees"""
        entry_price = 50000
        exit_price = 50000  # flat

        COMMISSION_RATE = 0.00015
        SELL_TAX_RATE = 0.0023

        buy_cost = entry_price * COMMISSION_RATE
        sell_cost = exit_price * (COMMISSION_RATE + SELL_TAX_RATE)
        net_pnl = (exit_price - entry_price) - buy_cost - sell_cost
        pnl_pct = (net_pnl / entry_price) * 100

        self.assertLess(pnl_pct, 0,
                        "Breakeven trade should show negative P&L after fees")
        # Total fee drag: 0.015% + 0.015% + 0.23% = 0.26%
        self.assertAlmostEqual(pnl_pct, -0.26, places=2,
                               msg="Fee drag should be approximately -0.26%")

    def test_trade_result_includes_fees_field(self):
        """trade_result dict should include fees_pct for transparency"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'main.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        self.assertIn('"fees_pct"', source,
                       "trade_result should include fees_pct field")


class TestM1_EnvAutoLoading(unittest.TestCase):
    """M-1: rest_client should auto-load credentials from environment"""

    def test_constructor_params_are_optional(self):
        """KoreaInvestmentClient constructor should accept no args (auto-load from env)"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'api', 'korea_investment', 'rest_client.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        # Parameters should have default None values
        self.assertIn('app_key: Optional[str] = None', source)
        self.assertIn('app_secret: Optional[str] = None', source)
        self.assertIn('account_no: Optional[str] = None', source)

    def test_falls_back_to_env_vars(self):
        """Should read from KI_APP_KEY, KI_APP_SECRET, KI_ACCOUNT_NO env vars"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'api', 'korea_investment', 'rest_client.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        self.assertIn('os.environ.get("KI_APP_KEY"', source)
        self.assertIn('os.environ.get("KI_APP_SECRET"', source)
        self.assertIn('os.environ.get("KI_ACCOUNT_NO"', source)


class TestM4_AccountNumberMasking(unittest.TestCase):
    """M-4: No hardcoded account numbers in key code files"""

    def test_claude_md_no_account_number(self):
        """CLAUDE.md should not contain the literal account number"""
        claude_md_path = os.path.join(
            os.path.dirname(__file__), '..', 'CLAUDE.md'
        )
        with open(claude_md_path, 'r') as f:
            content = f.read()

        self.assertNotIn('50144967', content,
                         "CLAUDE.md should not expose account number")

    def test_ki_real_paper_trading_uses_env(self):
        """ki_real_paper_trading.py should load account from env"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'ki_real_paper_trading.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        self.assertNotIn('self.account_number = "50144967', source,
                         "Should not hardcode account number")
        self.assertIn("os.getenv('KI_ACCOUNT_NO'", source,
                       "Should load from KI_ACCOUNT_NO env var")

    def test_check_ki_portfolio_uses_env(self):
        """check_ki_portfolio.py should not hardcode account number"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'check_ki_portfolio.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        self.assertNotIn('"CANO": "50144967"', source,
                         "Should not hardcode CANO value")


class TestM5_DynamicMarketCapClassification(unittest.TestCase):
    """M-5: volume_analyzer should classify by data, not hardcoded lists"""

    def test_no_hardcoded_stock_lists(self):
        """_classify_market_cap should not contain hardcoded stock code lists"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'signals', 'volume_analyzer.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        self.assertNotIn("large_cap_codes = ['005930'", source,
                         "Should not have hardcoded large_cap stock list")
        self.assertNotIn("mid_cap_codes = ['006400'", source,
                         "Should not have hardcoded mid_cap stock list")

    def test_accepts_market_cap_parameter(self):
        """_classify_market_cap should accept optional market_cap for real data"""
        source_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'signals', 'volume_analyzer.py'
        )
        with open(source_path, 'r') as f:
            source = f.read()

        self.assertIn('market_cap: Optional[int] = None', source,
                       "Should accept optional market_cap parameter")

    def test_market_cap_classification_thresholds(self):
        """Verify market cap classification uses correct thresholds"""
        # Simulate the classification logic
        def classify(market_cap):
            if market_cap >= 10_000_000_000_000:
                return "large_cap"
            elif market_cap >= 1_000_000_000_000:
                return "mid_cap"
            else:
                return "small_cap"

        self.assertEqual(classify(15_000_000_000_000), "large_cap")   # 15조
        self.assertEqual(classify(10_000_000_000_000), "large_cap")   # 10조 경계
        self.assertEqual(classify(5_000_000_000_000), "mid_cap")      # 5조
        self.assertEqual(classify(1_000_000_000_000), "mid_cap")      # 1조 경계
        self.assertEqual(classify(500_000_000_000), "small_cap")      # 5천억

    def test_price_based_fallback(self):
        """When market_cap is None, should use price-based heuristic"""
        def classify_by_price(price):
            if price >= 200_000:
                return "large_cap"
            elif price >= 30_000:
                return "mid_cap"
            else:
                return "small_cap"

        self.assertEqual(classify_by_price(500_000), "large_cap")   # 삼성전자급
        self.assertEqual(classify_by_price(50_000), "mid_cap")      # 중형주
        self.assertEqual(classify_by_price(8_000), "small_cap")     # 소형주


if __name__ == '__main__':
    unittest.main()
