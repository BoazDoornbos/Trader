export type BotStatus = 'idle' | 'scanning' | 'opportunity_found' | 'executing' | 'error' | 'stopped'

export interface PnLPoint {
  time: string
  pnl: number
}

export interface Opportunity {
  market_id: string
  market_question: string
  yes_price?: number
  no_price?: number
  sum_price?: number
  spread?: number
  profit_pct: number
  profit_usdc: number
  status: string
  detected_at: string
  outcomes?: string[]
  outcome_prices?: Record<string, number>
  num_outcomes?: number
  // Cross-market fields
  market_a?: string
  market_b?: string
  price_a?: number
  price_b?: number
  relationship?: string
  direction?: string
  // Market maker fields
  best_bid?: number
  best_ask?: number
  mid?: number
}

export interface Trade {
  id?: number
  bot_id: string
  opportunity_id?: number
  market_id: string
  market_question: string
  side: string
  price: number
  size: number
  fee: number
  pnl: number
  status: string
  created_at?: string
}

export interface BotState {
  bot_id: string
  name: string
  strategy: string
  description: string
  status: BotStatus
  total_pnl: number
  total_trades: number
  winning_trades: number
  win_rate: number
  total_opportunities: number
  current_opportunity: Opportunity | null
  last_error: string | null
  started_at: string | null
  last_scan: string | null
  pnl_series: PnLPoint[]
  is_demo: boolean
}

export interface DashboardSummary {
  total_pnl: number
  total_trades: number
  total_opportunities: number
  active_bots: number
  is_demo: boolean
}

export interface FullState {
  type: 'full_state'
  bots: Record<string, BotState>
  summary: DashboardSummary
}

export type WSMessage =
  | FullState
  | { type: 'bot_update'; bot: BotState }
  | { type: 'new_opportunity'; bot_id: string; opportunity: Opportunity }
  | { type: 'new_trade'; bot_id: string; trade: Trade }
  | { type: 'heartbeat' }
  | { type: 'pong' }
