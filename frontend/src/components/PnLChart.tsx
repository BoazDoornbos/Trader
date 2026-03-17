import { useMemo } from 'react'
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts'
import { BotState } from '../types'

const BOT_COLORS: Record<string, string> = {
  yes_no_bot: '#00d084',
  multi_outcome_bot: '#3b82f6',
  cross_market_bot: '#fbbf24',
  market_maker_bot: '#8b5cf6',
}

const BOT_SHORT_NAMES: Record<string, string> = {
  yes_no_bot: 'YES/NO',
  multi_outcome_bot: 'Multi',
  cross_market_bot: 'Cross',
  market_maker_bot: 'MM',
}

interface Props {
  bots: BotState[]
}

interface ChartPoint {
  time: string
  [botId: string]: string | number
}

export default function PnLChart({ bots }: Props) {
  const chartData = useMemo(() => {
    if (bots.length === 0) return []

    // Merge all pnl_series from all bots into a unified time series
    const allTimes = new Set<string>()
    bots.forEach((bot) => bot.pnl_series.forEach((p) => allTimes.add(p.time)))
    const sortedTimes = [...allTimes].sort()

    if (sortedTimes.length === 0) return []

    return sortedTimes.map((time): ChartPoint => {
      const point: ChartPoint = {
        time: new Date(time + (time.endsWith('Z') ? '' : 'Z')).toLocaleTimeString(),
      }
      bots.forEach((bot) => {
        const last = bot.pnl_series
          .filter((p) => p.time <= time)
          .slice(-1)[0]
        point[bot.bot_id] = last?.pnl ?? 0
      })
      return point
    })
  }, [bots])

  const totalPnl = bots.reduce((s, b) => s + b.total_pnl, 0)

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-sm font-semibold text-gray-200">P&L Over Time</h2>
        <div className="flex items-center gap-2">
          <span className="text-xs text-gray-400">Total:</span>
          <span
            className={`text-sm font-bold tabular-nums ${
              totalPnl >= 0 ? 'text-brand-green' : 'text-brand-red'
            }`}
          >
            {totalPnl >= 0 ? '+' : ''}${totalPnl.toFixed(2)}
          </span>
        </div>
      </div>

      {chartData.length < 2 ? (
        <div className="h-64 flex items-center justify-center text-gray-500 text-sm">
          Waiting for data...
        </div>
      ) : (
        <ResponsiveContainer width="100%" height={260}>
          <AreaChart data={chartData} margin={{ top: 5, right: 5, bottom: 5, left: 0 }}>
            <defs>
              {bots.map((bot) => (
                <linearGradient key={bot.bot_id} id={`grad_${bot.bot_id}`} x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={BOT_COLORS[bot.bot_id]} stopOpacity={0.2} />
                  <stop offset="95%" stopColor={BOT_COLORS[bot.bot_id]} stopOpacity={0} />
                </linearGradient>
              ))}
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#22262f" />
            <XAxis
              dataKey="time"
              tick={{ fontSize: 10, fill: '#6b7280' }}
              tickLine={false}
              axisLine={false}
              interval="preserveStartEnd"
            />
            <YAxis
              tick={{ fontSize: 10, fill: '#6b7280' }}
              tickLine={false}
              axisLine={false}
              tickFormatter={(v) => `$${v.toFixed(1)}`}
              width={50}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: '#111318',
                border: '1px solid #22262f',
                borderRadius: '10px',
                fontSize: '11px',
                color: '#fff',
              }}
              formatter={(v: number, name: string) => [`$${v.toFixed(4)}`, BOT_SHORT_NAMES[name] ?? name]}
            />
            <Legend
              formatter={(value) => (
                <span style={{ fontSize: '11px', color: '#9ca3af' }}>
                  {BOT_SHORT_NAMES[value] ?? value}
                </span>
              )}
            />
            {bots.map((bot) => (
              <Area
                key={bot.bot_id}
                type="monotone"
                dataKey={bot.bot_id}
                stroke={BOT_COLORS[bot.bot_id]}
                strokeWidth={1.5}
                fill={`url(#grad_${bot.bot_id})`}
                dot={false}
                connectNulls
              />
            ))}
          </AreaChart>
        </ResponsiveContainer>
      )}
    </div>
  )
}
