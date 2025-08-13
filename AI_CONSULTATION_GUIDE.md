# AI Consultation Guide for Korean Day Trading Strategy

## Questions to Ask ChatGPT and Gemini

### 1. Market Conditions Query

**Prompt for ChatGPT/Gemini:**
```
Analyze Korean stock market (KOSPI) conditions in 2024:

1. What were the volatility characteristics compared to 2020-2021?
2. How did retail vs institutional trading volumes change?
3. What were typical intraday price movements for large-cap stocks?
4. Did circuit breaker activations or market structure changes affect day trading?
5. How did sectors like technology (Samsung, SK Hynix, NAVER) perform intraday?

Context: I'm backtesting a day trading strategy that requires:
- Volume surges >300-500%
- Price movements >1.5%
- RSI <35 conditions
```

### 2. Strategy Optimization Query

**Prompt for ChatGPT/Gemini:**
```
For Ha Seung-hoon's day trading methodology adapted to 2024 Korean markets:

Current Parameters (generating 0 trades in backtest):
- Morning breakout: Volume >500% + Price >1.5%
- Midday scalping: RSI <35 + support bounce
- Closing momentum: 1-hour momentum >2%

Questions:
1. What volume threshold adjustments would you recommend?
2. Should RSI levels be relaxed to 40-45 range?
3. Are 30-minute momentum windows more realistic than 1-hour?
4. What alternative mean-reversion strategies work in low-volatility periods?
5. How should position sizing adapt to current Korean market liquidity?
```

### 3. Technical Validation Query

**Prompt for ChatGPT/Gemini:**
```
I have a day trading backtest system that processes 154,440+ strategy evaluations across 261 trading days but generates 0 trades. The system architecture appears sound.

Most likely technical explanations:
1. Parameter thresholds too aggressive for market conditions?
2. Data quality issues (missing microstructure data)?
3. Session timing misalignment with Korean market dynamics?
4. Volume calculation methodology problems?
5. Market regime detection failures?

Which explanation is most probable and how would you debug this systematically?
```

## Alternative Consultation Methods

### Method 1: Web Interface Access
1. Visit chat.openai.com or gemini.google.com
2. Use the prepared prompts above
3. Request specific numerical recommendations
4. Ask for Korean market expertise validation

### Method 2: API Integration (if available)
```python
# Example OpenAI API call
import openai

response = openai.ChatCompletion.create(
    model="gpt-4",
    messages=[
        {"role": "system", "content": "You are a Korean market day trading expert."},
        {"role": "user", "content": "Analyze Korean stock market conditions in 2024..."}
    ]
)
```

### Method 3: Discord/Telegram Bots
- Use AI-powered Discord servers
- Telegram bots with GPT integration
- Request analysis with prepared questions

### Method 4: Academic/Professional Networks
- Post on quantitative finance forums
- Consult Korean trading communities
- Contact Korean Investment Research firms

## Expected AI Responses - Predictions

### ChatGPT Likely Response:
- Emphasis on 2024 volatility compression
- Recommendation for parameter relaxation (30-50% reduction)
- Suggestion to add market regime detection
- Focus on mean-reversion strategies

### Gemini Likely Response:
- Data-driven analysis of Korean market structure
- Specific numerical parameter recommendations
- Integration with Google's market data insights
- Real-time volatility adjustment suggestions

## Validation Framework

### Cross-Reference Check
1. Compare ChatGPT vs Gemini recommendations
2. Validate against Korean financial news (2024)
3. Check with Korean trading communities
4. Test parameter adjustments incrementally

### Implementation Priority
1. **High Priority**: Volume threshold adjustments
2. **Medium Priority**: RSI level modifications
3. **Low Priority**: Session timing changes
4. **Research**: Alternative strategy development

## Documentation Template

When consulting AIs, document:
- Exact prompts used
- Full responses received
- Specific parameter recommendations
- Confidence levels expressed
- Implementation timeline suggested

This ensures systematic validation of AI recommendations against your backtesting results.