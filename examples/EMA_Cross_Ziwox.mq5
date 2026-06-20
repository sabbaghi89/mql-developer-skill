//+------------------------------------------------------------------+
//|                                          EMA_Cross_Ziwox.mq5     |
//|                            Copyright 2018-2026, Ziwox Co         |
//|                          https://www.mql5.com/en/users/ssabbaghi |
//+------------------------------------------------------------------+
#property copyright   "Copyright © 2018-2026 Ziwox"
#property link        "https://www.mql5.com/en/users/ssabbaghi"
#property version     "1.0"
#property description "EMA(fast/slow) cross EA with fixed-percentage risk sizing"

#define ExpertName "EMA_Cross_Ziwox"
#define OBJPREFIX  "ZXOBJ_"

#include <Trade/Trade.mqh>

//--- inputs ---------------------------------------------------------
input int    InpFastPeriod = 50;     // Fast EMA period
input int    InpSlowPeriod = 200;    // Slow EMA period
input double InpRiskPercent = 1.0;   // Risk per trade (% of balance)
input double InpSLpoints    = 500;   // Stop loss (points)
input double InpRR          = 2.0;   // Reward : Risk
input ulong  InpMagic       = 20260620;

//--- signal architecture (per project structure) -------------------
enum SIGNAL_TYPE { SIGNAL_NONE, SIGNAL_BUY, SIGNAL_SELL };
struct TradeSignal {
   SIGNAL_TYPE type;
   double      entryPrice;
   double      stopLoss;
   double      takeProfit;
   double      slDistance;
   double      rrRatio;
   int         confluenceScore;
   string      reason;
   datetime    signalTime;
};

//--- globals --------------------------------------------------------
int    hFast, hSlow;
CTrade trade;

//+------------------------------------------------------------------+
int OnInit() {
   hFast = iMA(_Symbol, _Period, InpFastPeriod, 0, MODE_EMA, PRICE_CLOSE);
   hSlow = iMA(_Symbol, _Period, InpSlowPeriod, 0, MODE_EMA, PRICE_CLOSE);
   if(hFast == INVALID_HANDLE || hSlow == INVALID_HANDLE) {
      Print("Indicator handle creation failed");
      return INIT_FAILED;
   }
   trade.SetExpertMagicNumber(InpMagic);
   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason) {
   IndicatorRelease(hFast);
   IndicatorRelease(hSlow);
}

//+------------------------------------------------------------------+
//| Lot sizing: fixed percentage risk                                |
//+------------------------------------------------------------------+
double CalculateLot(double slPoints) {
   double balance   = AccountInfoDouble(ACCOUNT_BALANCE);
   double tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double tickSize  = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tickValue <= 0 || tickSize <= 0 || slPoints <= 0) return 0.0;
   double riskMoney = balance * InpRiskPercent / 100.0;
   double lossPerLot = (slPoints * _Point / tickSize) * tickValue;
   double lots = (lossPerLot > 0) ? riskMoney / lossPerLot : 0.0;
   double minLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double step   = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   lots = MathFloor(lots / step) * step;
   return MathMax(lots, minLot);
}

//+------------------------------------------------------------------+
//| Strategy signal: EMA cross on the last closed bar                |
//+------------------------------------------------------------------+
TradeSignal GetSignal() {
   TradeSignal sig; sig.type = SIGNAL_NONE; sig.confluenceScore = 0;
   double fast[2], slow[2];
   if(CopyBuffer(hFast, 0, 1, 2, fast) < 2) return sig;
   if(CopyBuffer(hSlow, 0, 1, 2, slow) < 2) return sig;
   bool crossUp   = (fast[0] <= slow[0] && fast[1] >  slow[1]);
   bool crossDown = (fast[0] >= slow[0] && fast[1] <  slow[1]);
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double slDist = InpSLpoints * _Point;
   if(crossUp) {
      sig.type = SIGNAL_BUY;  sig.entryPrice = ask;
      sig.stopLoss = NormalizeDouble(ask - slDist, _Digits);
      sig.takeProfit = NormalizeDouble(ask + slDist * InpRR, _Digits);
   } else if(crossDown) {
      sig.type = SIGNAL_SELL; sig.entryPrice = bid;
      sig.stopLoss = NormalizeDouble(bid + slDist, _Digits);
      sig.takeProfit = NormalizeDouble(bid - slDist * InpRR, _Digits);
   } else return sig;
   sig.slDistance      = InpSLpoints;
   sig.rrRatio         = InpRR;
   sig.confluenceScore = 1;
   sig.reason          = "EMA_Cross";
   sig.signalTime      = TimeCurrent();
   return sig;
}

//+------------------------------------------------------------------+
datetime lastBar = 0;
void OnTick() {
   datetime curBar = (datetime)SeriesInfoInteger(_Symbol, _Period, SERIES_LASTBAR_DATE);
   if(curBar == lastBar) return;        // act once per new bar
   lastBar = curBar;
   if(PositionSelect(_Symbol)) return;  // one position at a time

   TradeSignal sig = GetSignal();
   if(sig.type == SIGNAL_NONE) return;
   double lot = CalculateLot(sig.slDistance);
   if(lot <= 0) { Print("Lot calc returned 0"); return; }

   bool ok = (sig.type == SIGNAL_BUY)
      ? trade.Buy(lot, _Symbol, sig.entryPrice, sig.stopLoss, sig.takeProfit, ExpertName)
      : trade.Sell(lot, _Symbol, sig.entryPrice, sig.stopLoss, sig.takeProfit, ExpertName);
   if(!ok) PrintFormat("Order failed retcode=%d %s", trade.ResultRetcode(), trade.ResultRetcodeDescription());
}
//+------------------------------------------------------------------+
