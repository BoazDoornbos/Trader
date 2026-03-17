import { Target, TrendingUp } from 'lucide-react'
import { Opportunity } from '../types'

const BOT_LABELS: Record<string, string> = {
  yes_no_bot: 'YES/NO',
  multi_outcome_bot: 'Multi',
  cross_market_bot: 'Cross',
  market_maker_bot: 'MM',
}

const BOT_COLORS: Record<string, string> = {
  yes_no_bot: 'text-brand-green',
  multi_outcome_bot: 'text-brand-blue',
  cross_market_bot: 'text-brand-yellow',
  market_maker_bot: 'text-brand-purple',
}

interface Props {
  opportunities: Array<Opportunity & { bot_id: string }>
}

export default function OpportunityFeed({ opportunities }: Props) {
  return (
    <div className="card h-full flex flex-col">
      <div className="flex items-center gap-2 mb-4">
        <Target className="w-4 h-4 text-brand-yellow" />
        <h2 className="text-sm font-semibold text-gray-200">Live Opportunities</h2>
        <span className="ml-auto text-xs text-gray-500">{opportunities.length} total</span>
      </div>

      <div className="flex-1 overflow-y-auto space-y-2 pr-1 max-h-[380px]">
        {opportunities.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-12 text-gray-500 text-sm">
            <Target className="w-8 h-8 mb-2 opacity-30" />
            <p>Scanning for opportunities...</p>
          </div>
        ) : (
          opportunities.map((opp, i) => (
            <div
              key={`${opp.bot_id}_${opp.detected_at}_${i}`}
              className="bg-dark-700/60 border border-dark-600 rounded-lg p-3 animate-fade-in"
            >
              <div className="flex items-start justify-between gap-2 mb-1">
                <span
                  className={`text-xs font-semibold badge bg-dark-600 ${
                    BOT_COLORS[opp.bot_id] ?? 'text-gray-400'
                  }`}
                >
                  {BOT_LABELS[opp.bot_id] ?? opp.bot_id}
                </span>
                <span className="text-brand-green text-xs font-mono font-bold">
                  +{(opp.profit_pct * 100).toFixed(2)}%
                </span>
              </div>
              <p className="text-xs text-gray-300 leading-tight truncate mb-1.5">
                {opp.market_question}
              </p>
              <div className="flex items-center justify-between text-xs text-gray-500">
                <span className="font-mono">
                  {opp.yes_price != null && opp.no_price != null
                    ? `${opp.yes_price.toFixed(3)} + ${opp.no_price.toFixed(3)} = ${opp.sum_price?.toFixed(3)}`
                    : opp.spread != null
                    ? `spread: ${(opp.spread * 100).toFixed(1)}%`
                    : ''}
                </span>
                <span>
                  ~${opp.profit_usdc?.toFixed(2)}
                </span>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
