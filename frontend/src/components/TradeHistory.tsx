import { BarChart2, CheckCircle, XCircle, Clock } from 'lucide-react'
import { Trade } from '../types'

const BOT_LABELS: Record<string, string> = {
  yes_no_bot: 'YES/NO',
  multi_outcome_bot: 'Multi',
  cross_market_bot: 'Cross',
  market_maker_bot: 'MM',
}

const BOT_COLORS: Record<string, string> = {
  yes_no_bot: 'text-brand-green bg-brand-green/10',
  multi_outcome_bot: 'text-brand-blue bg-brand-blue/10',
  cross_market_bot: 'text-brand-yellow bg-brand-yellow/10',
  market_maker_bot: 'text-brand-purple bg-brand-purple/10',
}

function StatusIcon({ status }: { status: string }) {
  if (status === 'filled') return <CheckCircle className="w-3.5 h-3.5 text-brand-green" />
  if (status === 'failed') return <XCircle className="w-3.5 h-3.5 text-brand-red" />
  return <Clock className="w-3.5 h-3.5 text-brand-yellow" />
}

interface Props {
  trades: Trade[]
}

export default function TradeHistory({ trades }: Props) {
  return (
    <div className="card">
      <div className="flex items-center gap-2 mb-4">
        <BarChart2 className="w-4 h-4 text-brand-blue" />
        <h2 className="text-sm font-semibold text-gray-200">Trade History</h2>
        <span className="ml-auto text-xs text-gray-500">{trades.length} trades</span>
      </div>

      {trades.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-10 text-gray-500 text-sm">
          <BarChart2 className="w-8 h-8 mb-2 opacity-30" />
          <p>No trades executed yet</p>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-gray-500 border-b border-dark-600">
                <th className="text-left py-2 pr-4">Bot</th>
                <th className="text-left py-2 pr-4">Market</th>
                <th className="text-left py-2 pr-4">Side</th>
                <th className="text-right py-2 pr-4">Size</th>
                <th className="text-right py-2 pr-4">Price</th>
                <th className="text-right py-2 pr-4">Fee</th>
                <th className="text-right py-2 pr-4">P&L</th>
                <th className="text-center py-2 pr-4">Status</th>
                <th className="text-right py-2">Time</th>
              </tr>
            </thead>
            <tbody>
              {trades.map((trade, i) => {
                const pnlPositive = trade.pnl >= 0
                return (
                  <tr
                    key={`trade_${i}`}
                    className="border-b border-dark-700/50 hover:bg-dark-700/30 transition-colors animate-fade-in"
                  >
                    <td className="py-2 pr-4">
                      <span
                        className={`badge text-xs ${
                          BOT_COLORS[trade.bot_id] ?? 'text-gray-400 bg-dark-600'
                        }`}
                      >
                        {BOT_LABELS[trade.bot_id] ?? trade.bot_id}
                      </span>
                    </td>
                    <td className="py-2 pr-4 max-w-[200px]">
                      <span className="text-gray-300 truncate block">{trade.market_question}</span>
                    </td>
                    <td className="py-2 pr-4">
                      <span className="text-gray-400 font-mono">{trade.side}</span>
                    </td>
                    <td className="py-2 pr-4 text-right font-mono text-gray-300">
                      ${trade.size.toFixed(2)}
                    </td>
                    <td className="py-2 pr-4 text-right font-mono text-gray-300">
                      {trade.price.toFixed(4)}
                    </td>
                    <td className="py-2 pr-4 text-right font-mono text-brand-red">
                      -${trade.fee.toFixed(4)}
                    </td>
                    <td className="py-2 pr-4 text-right font-mono font-bold">
                      <span className={pnlPositive ? 'text-brand-green' : 'text-brand-red'}>
                        {pnlPositive ? '+' : ''}${trade.pnl.toFixed(4)}
                      </span>
                    </td>
                    <td className="py-2 pr-4 text-center">
                      <StatusIcon status={trade.status} />
                    </td>
                    <td className="py-2 text-right text-gray-500">
                      {trade.created_at
                        ? new Date(
                            trade.created_at.endsWith('Z') ? trade.created_at : trade.created_at + 'Z'
                          ).toLocaleTimeString()
                        : '—'}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
