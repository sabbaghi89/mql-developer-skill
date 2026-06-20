JUST If user Ask to implement SMC strategy:
----------------------------------------------------------------------------------------------------
Signal Generation Flow if user aks to SMC strategy:
1. HTF Bias Check     (D1/H4 direction)
2. Liquidity Sweep    (BSL or SSL taken)
3. CHoCH Confirmed    (M15 structure shift)
4. OB/FVG Identified  (entry zone defined)
5. Session Active     (killzone timing)
6. Confluence Score   (≥2 = valid signal)
7. STradeSignal built and returned
8. Other Custom indicator confirmation
----------------------------------------------------------------------------------------------------
Core Signal: SMC London Open Gold (Primary)
STradeSignal CSignalEngine::GetGoldLondonSignal() {
   STradeSignal sig;
   sig.type = SIGNAL_NONE;
   sig.confluenceScore = 0;

   // --- Factor 1: HTF Bias (H4) ---
   double h4_ema50 = iMA(_Symbol, PERIOD_H4, 50, 0, MODE_EMA, PRICE_CLOSE, 1);
   double h4_close = iClose(_Symbol, PERIOD_H4, 1);
   bool htfBullish = (h4_close > h4_ema50);
   bool htfBearish = (h4_close < h4_ema50);
   if(htfBullish || htfBearish) sig.confluenceScore++;

   // --- Factor 2: Asian Range (define 20:00-00:00 UTC) ---
   double asianHigh = GetAsianRangeHigh();  // See references/smc-signals.md
   double asianLow  = GetAsianRangeLow();

   // --- Factor 3: Liquidity Sweep Detection ---
   double m15_high = iHigh(_Symbol, PERIOD_M15, 1);
   double m15_low  = iLow(_Symbol, PERIOD_M15, 1);
   bool bslSwept = (m15_high > asianHigh);  // Buy-side liquidity taken
   bool sslSwept = (m15_low  < asianLow);   // Sell-side liquidity taken

   if(!bslSwept && !sslSwept) return sig;   // No sweep = no trade
   sig.confluenceScore++;

   // --- Factor 4: CHoCH on M15 ---
   bool choch = DetectCHoCH(PERIOD_M15, bslSwept ? MODE_BEARISH : MODE_BULLISH);
   if(!choch) return sig;
   sig.confluenceScore++;

   // --- Factor 5: FVG in retracement ---
   SFairValueGap fvg = FindFVG(PERIOD_M15, bslSwept ? FVG_BEARISH : FVG_BULLISH, 3);
   if(!fvg.isValid) return sig;
   sig.confluenceScore++;

   // --- Minimum confluence check ---
   if(sig.confluenceScore < 2) return sig;

   // --- Build signal ---
   double atr = iATR(_Symbol, PERIOD_H1, 14, 1);
   if(bslSwept && htfBearish) {
      sig.type       = SIGNAL_SELL;
      sig.entryPrice = fvg.high;               // Sell from FVG top
      sig.stopLoss   = fvg.high + atr * 1.5;
      sig.takeProfit = fvg.high - atr * 3.0;
   } else if(sslSwept && htfBullish) {
      sig.type       = SIGNAL_BUY;
      sig.entryPrice = fvg.low;                // Buy from FVG bottom
      sig.stopLoss   = fvg.low - atr * 1.5;
      sig.takeProfit = fvg.low + atr * 3.0;
   }
   sig.slDistance  = MathAbs(sig.entryPrice - sig.stopLoss) / _Point;
   sig.rrRatio     = MathAbs(sig.takeProfit - sig.entryPrice) /
                     MathAbs(sig.stopLoss   - sig.entryPrice);
   sig.reason      = "LiqSweep+CHoCH+FVG+HTFBias";
   sig.signalTime  = TimeCurrent();
   return sig;
}
----------------------------------------------------------------------------------------------------
CHoCH Detection Function:
bool DetectCHoCH(ENUM_TIMEFRAMES tf, int expectedDirection) {
   // Track last 3 swing points
   double swingHigh[3], swingLow[3];
   int swingHighBar[3], swingLowBar[3];
   int swingCount = 0;

   for(int i = 2; i < 50 && swingCount < 3; i++) {
      double hi = iHigh(_Symbol, tf, i);
      double lo = iLow(_Symbol, tf, i);
      bool isSwingHigh = (hi > iHigh(_Symbol, tf, i-1) &&
                          hi > iHigh(_Symbol, tf, i+1));
      bool isSwingLow  = (lo < iLow(_Symbol, tf, i-1) &&
                          lo < iLow(_Symbol, tf, i+1));
      // Store swing points... (simplified logic)
      if(isSwingHigh || isSwingLow) swingCount++;
   }

   // Bullish CHoCH: price makes a higher high after a series of lower highs
   // Bearish CHoCH: price makes a lower low after a series of higher lows
   // Full implementation in references/smc-signals.md
   return false; // placeholder
}
----------------------------------------------------------------------------------------------------
FVG (Fair Value Gap) Detection
struct SFairValueGap {
   bool   isValid;
   double high;
   double low;
   double mid;
   int    barIndex;
};

SFairValueGap FindFVG(ENUM_TIMEFRAMES tf, int direction, int lookback) {
   SFairValueGap fvg;
   fvg.isValid = false;

   for(int i = 1; i < lookback; i++) {
      double c2_low  = iLow(_Symbol, tf, i+1);   // Candle 2 (oldest)
      double c2_high = iHigh(_Symbol, tf, i+1);
      double c1_low  = iLow(_Symbol, tf, i);     // Candle 1 (middle)
      double c1_high = iHigh(_Symbol, tf, i);
      double c0_low  = iLow(_Symbol, tf, i-1);   // Candle 0 (newest)
      double c0_high = iHigh(_Symbol, tf, i-1);

      // Bullish FVG: candle 0 low > candle 2 high (gap between them)
      if(direction == FVG_BULLISH && c0_low > c2_high) {
         fvg.isValid  = true;
         fvg.low      = c2_high;   // Bottom of gap
         fvg.high     = c0_low;    // Top of gap
         fvg.mid      = (fvg.high + fvg.low) / 2.0;
         fvg.barIndex = i;
         return fvg;
      }
      // Bearish FVG: candle 0 high < candle 2 low
      if(direction == FVG_BEARISH && c0_high < c2_low) {
         fvg.isValid  = true;
         fvg.high     = c2_low;    // Top of gap
         fvg.low      = c0_high;   // Bottom of gap
         fvg.mid      = (fvg.high + fvg.low) / 2.0;
         fvg.barIndex = i;
         return fvg;
      }
   }
   return fvg;
}
----------------------------------------------------------------------------------------------------
Confluence Scoring System: Always calculate confluence score before executing

int CalculateConfluence(bool htfAligned, bool liquiditySwept,
                        bool chochConfirmed, bool inFVG,
                        bool inOrderBlock, bool sessionActive,
                        bool volumeConfirms, bool indicatorAligned) {
   int score = 0;
   if(htfAligned)        score += 2;  // HTF alignment = 2 points (most important)
   if(liquiditySwept)    score += 2;  // Liquidity sweep = 2 points
   if(chochConfirmed)    score += 2;  // CHoCH = 2 points
   if(inFVG)             score += 1;
   if(inOrderBlock)      score += 1;
   if(sessionActive)     score += 1;
   if(volumeConfirms)    score += 1;
   if(indicatorAligned)  score += 1;
   return score;
   // Minimum to trade: 4 points
   // High confidence:  7+ points
}
----------------------------------------------------------------------------------------------------
Response Format for Signal Queries:

Show the full signal struct used
List each confluence factor explicitly
Show entry, SL, and TP calculation code
Flag any missing filters (session, spread, regime)
Suggest alternative confluence factors if score is weak
----------------------------------------------------------------------------------------------------
ICT / Smart Money Concepts (SMC) Reference
These concepts are commonly used in modern retail trading strategies:

Liquidity: Price hunts stop-loss clusters above highs (BSL) or below lows (SSL) before reversing Order Block (OB): Last bearish candle before a bullish move (bullish OB) or vice versa Fair Value Gap (FVG): 3-candle pattern where middle candle creates a gap; price tends to fill Break of Structure (BoS): Confirms trend continuation Change of Character (CHoCH): First sign of trend reversal Killzones (high-probability entry windows):

London Open: 07:00–09:00 UTC
New York Open: 12:00–14:00 UTC
London Close: 14:00–16:00 UTC
Asian Range: 20:00–00:00 UTC (range definition, not breakout)
----------------------------------------------------------------------------------------------------

