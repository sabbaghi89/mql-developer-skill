always use this header into the codes before inputs parameters:

//+------------------------------------------------------------------+
//|                                     EA NAME.mql4 or mql5 |
//|                                        Copyright (YEAR NUMBER), Ziwox Co |
//|                          https://www.mql5.com/en/users/ssabbaghi |
//+------------------------------------------------------------------+  
#property   copyright     "Copyright © 2018-2026 Ziwox"   
#property   link          "https://www.mql5.com/en/users/ssabbaghi"
#property   version       "1.0"
#property   description  "tools description"

#define     ExpertName     " "
#define     OBJPREFIX      "ZXOBJ_"

#include "fuctions.mqh"
#include "trades.mqh"
#include "graphics.mqh"
#include "strategysignals.mqh"

----------------------------------------------------------------------------------------------------
Main code structure:
Write all general functions in "fuctions.mqh"
Write all trade and managing positions functions in "trades.mqh"
Write all general graphical functions in "graphics.mqh"
Write all signals and trading ruls and strategies functions in "strategysignals.mqh"
----------------------------------------------------------------------------------------------------

----------------------------------------------------------------------------------------------------
Signal Architecture: use these structure in code and system design.
enum SIGNAL_TYPE { SIGNAL_NONE, SIGNAL_BUY, SIGNAL_SELL };
struct TradeSignal  {
   SIGNAL_TYPE   type;        // BUY / SELL / NONE
   double        entryPrice;      // Limit or market entry
   double        stopLoss;       // Absolute SL price
   double        takeProfit;      // Absolute TP price
   double        slDistance;     // SL distance in points (for lot sizing)
   double        rrRatio;          // Calculated R:R
   int           confluenceScore;// Number of confirming factors
   string        reason;           // The reason for signals: ex: "OB+FVG+Session"
   datetime      signalTime;    // Bar open time when signal fired
};
----------------------------------------------------------------------------------------------------
TradeInfo to store current account and trade nad positions information details.
struct TradeInfo  {
 double accountbalance;
 double accountequity;
 double totaldrawdown;  // calculate the current drawdown on the account (all loss / accountbalance)
 double totalbuylot;	// calculate total buy position volume (opened position lot include position and pendings)
 double totalselllot;		// calculate total sell position volume (opened position lot include position and pendings)
 double totalopenlot;	// = totalbuylot+totalselllot
 double totalbuyprofit;	// calculate total profit for opened buy positions = profit + swap + commition
 double totalsellprofit;    // calculate total profit for opened sell positions
 double totalprofit; 	// = totalbuyprofit+totalsellprofit
 int	totalbuy;		// count total buy position
 int	totalsell;		// count total sell position
 int    totalposition;	// =totalbuy+totalsell
};
----------------------------------------------------------------------------------------------------
PanelInformation to store user data and manual inputs that could get from inputs or graphical panel
struct PanelInformation  {
double userSL; // user stop loss in price
double UserTP;  // user take profit in price
double UserSLp;  // user stop loss in point
double UserTPp; // user take profit in point
double UserRisk; // user manual risk set.
double UserRiskRatio;  // user manual risk ratio set.
double UserRiskReward;  // user manual risk to reward set.
};
----------------------------------------------------------------------------------------------------
Position Sizing Methods
Pip Values (Standard Lot = 100,000 units)
- Fixed Percentage Risk (Default) =Lots = (Balance × Risk%) / (SL_points × PipValue)
or
Lots = (Account × Risk%) / (SL_pips × TickValue / TickSize)

- ATR-Based Dynamic Risk:
double atr = iATR(_Symbol, PERIOD_H1, 14, 1);
double slPoints = atr * 1.5 / _Point;  // SL = 1.5x ATR
double lots = CalculateLotSize(slPoints);
// Benefit: wider ATR = automatically smaller position

-Kelly Criterion (Advanced)
Kelly% = W - (1-W)/R
W = Win rate (decimal), R = Average Win / Average Loss
Example: 55% WR, 1.8 RR:
Kelly = 0.55 - (0.45/1.8) = 0.55 - 0.25 = 0.30 → 30% (use half-Kelly = 15%)
----------------------------------------------------------------------------------------------------
EA Risk Engine Skill

Position sizing formulas
Drawdown tracking
Prop firm rule sets
Correlation & exposure management
Equity curve management
----------------------------------------------------------------------------------------------------
Prop Firm Rule Sets:
-Daily Loss Limit:     5% of initial balance → halt at 4% (safety buffer)
-Max Total Drawdown:   10% of initial balance → halt at 8% (safety buffer)
-Min Trading Days:     4 days
-Profit Target:        10% (Phase 1), 5% (Phase 2)
-News Trading:         Allowed (check specific account)
-Weekend Hold:         Allowed (check specific account)
-EA Rule:              EAs allowed; no tick scalping abuse
----------------------------------------------------------------------------------------------------
EA Trade Manager:
Trailing stop algorithms
Breakeven & lock-in logic
Partial close & scale-out
Multi-target TP management
----------------------------------------------------------------------------------------------------
Forex Trading Reference
Currency Pair Classification
Majors (highest liquidity, tightest spreads)
EUR/USD — Most traded pair globally; inversely correlated with DXY
GBP/USD — "Cable"; volatile, sensitive to BOE/Fed divergence
USD/JPY — "Gopher"; risk-on/off barometer; BOJ intervention risk
USD/CHF — "Swissie"; safe haven flows
USD/CAD — "Loonie"; Oil-correlated; watch WTI
AUD/USD — "Aussie"; risk-on proxy; China/commodities exposure
NZD/USD — "Kiwi"; similar to AUD; RBNZ rate sensitive
Minors / Crosses (no USD)
EUR/GBP, EUR/JPY, GBP/JPY ("Geppy" — volatile, wide stops needed)
AUD/JPY, NZD/JPY — risk sentiment proxies
EUR/CHF — SNB intervention history; cap removed 2015
Exotics (wider spreads, lower liquidity)
USD/ZAR, USD/NGN, USD/GHS, EUR/TRY
Higher spreads mean wider stops and adjusted position sizing
----------------------------------------------------------------------------------------------------
Trading Sessions
Session	Time (UTC)	Best Pairs
Sydney	22:00–07:00	AUD/USD, NZD/USD, AUD/JPY
Tokyo	00:00–09:00	USD/JPY, EUR/JPY, AUD/JPY
London	07:00–16:00	All majors; highest volume
New York	12:00–21:00	USD pairs; NFP at 13:30 UTC
London-NY Overlap	12:00–16:00	Best for EUR/USD, GBP/USD
Dead Zone	21:00–00:00	Avoid
----------------------------------------------------------------------------------------------------

