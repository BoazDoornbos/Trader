import { TrendingUp, TrendingDown, Clock, AlertCircle, Search, Zap, BarChart2 } from 'lucide-react'
import { BotState, BotStatus } from '../types'
import { LineChart, Line, ResponsiveContainer, Tooltip } from 'recharts'

const BOT_ICONS: Record<string, React.ElementType> = {
  yes_no_bot: Zap,
  multi_outcome_bot: BarChart2,
  cross_market_bot: Search,
  market_maker_bot: TrendingUp,
}

const BOT_COLORS: Record<string, string> = {
  yes_no_bot: 'text-brand-green border-brand-green/30 bg-brand-green/5',
  multi_outcome_bot: 'text-brand-blue border-brand-blue/30 bg-brand-blue/5',
  cross_market_bot: 'text-brand-yellow border-brand-yellow/30 bg-brand-yellow/5',
  market_maker_bot: 'text-brand-purple border-brand-purple/30 bg-brand-purple/5',
}

const BOT_LINE_COLORS: Record<string, string> = {
  yes_no_bot: '#00d084',
  multi_outcome_bot: '#3b82f6',
  cross_market_bot: '#fbbf24',
  market_maker_bot: '#8b5cf6',
}

const STATUS_LABELS: Record<BotStatus, string> = {
  idle: 'Idle',
  scanning: 'Scanning markets...',
  opportunity_found: 'Opportunity found!',
  executing: 'Executing trade...',
  error: 'Error',
  stopped: 'Stopped',
}

const STATUS_COLORS: Record<BotStatus, string> = {
  idle: 'text-gray-400',
  scanning: 'text-brand-blue',
  opportunity_found: 'text-brand-yellow',
  executing: 'text-brand-purple',
  error: 'text-brand-red',
  stopped: 'text-gray-600',
}

const PLACEHOLDER_BOTS: Record<string, { name: string; strategy: string; description: string }> = {
  yes_no_bot: {
    name: 'YES/NO Arbitrage',
    strategy: 'Binary Complementary Arbitrage',
    description: 'Buys YES + NO when combined ask price < $1.00 minus fees',
  },
  multi_outcome_bot: {
    name: 'Multi-Outcome Arb',
    strategy: 'Multi-Outcome Portfolio Arbitrage',
    description: 'Buys all outcomes in multi-option markets when total < $1.00',
  },
  cross_market_bot: {
    name: 'Cross-Market Scanner',
    strategy: 'Cross-Market Correlation Arbitrage',
    description: 'Detects pricing inconsistencies across logically related markets',
  },
  market_maker_bot: {
    name: 'Market Maker',
    strategy: 'Spread Capture / Market Making',
    description: 'Places limit orders on both sides of wide-spread markets',
  },
}

interface Props {
  bot: BotState | null
  botId?: string
}

export default function BotCard({ bot, botId }: Props) {
  const id = bot?.bot_id ?? botId ?? 'unknown'
  const info = PLACEHOLDER_BOTS[id]
  const Icon = BOT_ICONS[id] ?? Zap
  const colorClass = BOT_COLORS[id] ?? 'text-gray-400 border-gray-600 bg-dark-700'
  const lineColor = BOT_LINE_COLORS[id] ?? '#00d084'

  if (!bot) {
    return (
      <div className={`card border rounded-xl opacity-40`}>
        <div className="flex items-start justify-between mb-3">
          <div className="flex items-center gap-2">
            <div className={`p-2 rounded-lg border ${colorClass}`}>
              <Icon className="w-4 h-4" />
            </div>
            <div>
              <h3 className="font-semibold text-white text-sm">{info?.name ?? id}</h3>
              <p className="text-xs text-gray-500">{info?.strategy}</p>
            </div>
          </div>
          <span className="text-xs text-gray-600">Connecting...</span>
        </div>
      </div>
    )
  }

  const pnl = bot.total_pnl
  const pnlPositive = pnl >= 0
  const winRate = bot.win_rate

  return (
    <div className={`card border rounded-xl ${colorClass} animate-fade-in`}>
      {/* Header */}
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-2.5">
          <div className={`p-2 rounded-lg border ${colorClass}`}>
            <Icon className="w-4 h-4" />
          </div>
          <div>
            <h3 className="font-semibold text-white text-sm">{bot.name}</h3>
            <p className="text-xs text-gray-500">{bot.strategy}</p>
          </div>
        </div>
        <div className="flex items-center gap-1.5">
          <div className={`status-dot ${bot.status}`} />
          <span className={`text-xs ${STATUS_COLORS[bot.status]}`}>
            {STATUS_LABELS[bot.status]}
          </span>
        </div>
      </div>

      {/* Stats row */}
      <div className="grid grid-cols-3 gap-3 mb-4">
        <div className="bg-dark-700/60 rounded-lg p-2.5">
          <p className="text-xs text-gray-500 mb-1">P&L</p>
          <p className={`font-bold text-sm tabular-nums ${pnlPositive ? 'text-brand-green' : 'text-brand-red'}`}>
            {pnlPositive ? '+' : ''}${pnl.toFixed(2)}
          </p>
        </div>
        <div className="bg-dark-700/60 rounded-lg p-2.5">
          <p className="text-xs text-gray-500 mb-1">Trades</p>
          <p className="font-bold text-sm text-white tabular-nums">{bot.total_trades}</p>
        </div>
        <div className="bg-dark-700/60 rounded-lg p-2.5">
          <p className="text-xs text-gray-500 mb-1">Win Rate</p>
          <p className={`font-bold text-sm tabular-nums ${winRate >= 50 ? 'text-brand-green' : 'text-brand-red'}`}>
            {winRate.toFixed(0)}%
          </p>
        </div>
      </div>

      {/* Mini P&L Chart */}
      {bot.pnl_series.length > 1 && (
        <div className="mb-4 h-16">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={bot.pnl_series}>
              <Line
                type="monotone"
                dataKey="pnl"
                stroke={lineColor}
                strokeWidth={1.5}
                dot={false}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#1a1d24',
                  border: '1px solid #2d3140',
                  borderRadius: '8px',
                  fontSize: '11px',
                  color: '#fff',
                }}
                formatter={(v: number) => [`$${v.toFixed(4)}`, 'P&L']}
                labelFormatter={() => ''}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Current opportunity */}
      {bot.current_opportunity && (
        <div className="bg-brand-yellow/5 border border-brand-yellow/20 rounded-lg p-2.5 mb-3 animate-fade-in">
          <div className="flex items-center gap-1.5 mb-1">
            <AlertCircle className="w-3 h-3 text-brand-yellow" />
            <span className="text-xs font-semibold text-brand-yellow">Live Opportunity</span>
          </div>
          <p className="text-xs text-gray-300 truncate">
            {bot.current_opportunity.market_question}
          </p>
          <div className="flex gap-3 mt-1">
            <span className="text-xs text-brand-green font-mono">
              +{(bot.current_opportunity.profit_pct * 100).toFixed(2)}%
            </span>
            <span className="text-xs text-gray-400 font-mono">
              ~${bot.current_opportunity.profit_usdc?.toFixed(2)}
            </span>
          </div>
        </div>
      )}

      {/* Footer */}
      <div className="flex items-center justify-between text-xs text-gray-500">
        <span className="flex items-center gap-1">
          <Clock className="w-3 h-3" />
          {bot.last_scan ? new Date(bot.last_scan + 'Z').toLocaleTimeString() : 'Not scanned'}
        </span>
        <span>{bot.total_opportunities} opps found</span>
      </div>

      {bot.last_error && (
        <div className="mt-2 flex items-center gap-1.5 text-xs text-brand-red">
          <AlertCircle className="w-3 h-3" />
          {bot.last_error.slice(0, 60)}
        </div>
      )}
    </div>
  )
}
