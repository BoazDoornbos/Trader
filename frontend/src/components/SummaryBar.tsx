import { TrendingUp, TrendingDown, Zap, Target, BarChart2, Bot } from 'lucide-react'
import { DashboardSummary } from '../types'

interface Props {
  summary: DashboardSummary
}

function StatCard({
  label,
  value,
  icon: Icon,
  color,
  prefix,
  suffix,
}: {
  label: string
  value: string | number
  icon: React.ElementType
  color: string
  prefix?: string
  suffix?: string
}) {
  return (
    <div className="card flex items-center gap-4">
      <div className={`p-2.5 rounded-lg ${color}`}>
        <Icon className="w-5 h-5" />
      </div>
      <div>
        <p className="text-xs text-gray-400 mb-0.5">{label}</p>
        <p className="stat-value text-white">
          {prefix}
          {value}
          {suffix}
        </p>
      </div>
    </div>
  )
}

export default function SummaryBar({ summary }: Props) {
  const pnl = summary.total_pnl
  const pnlColor = pnl >= 0 ? 'text-brand-green' : 'text-brand-red'
  const PnLIcon = pnl >= 0 ? TrendingUp : TrendingDown

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
      <div className="card flex items-center gap-4">
        <div className={`p-2.5 rounded-lg ${pnl >= 0 ? 'bg-brand-green/10' : 'bg-brand-red/10'}`}>
          <PnLIcon className={`w-5 h-5 ${pnlColor}`} />
        </div>
        <div>
          <p className="text-xs text-gray-400 mb-0.5">Total P&L</p>
          <p className={`stat-value ${pnlColor}`}>
            {pnl >= 0 ? '+' : ''}${pnl.toFixed(2)}
          </p>
        </div>
      </div>

      <StatCard
        label="Total Trades"
        value={summary.total_trades}
        icon={BarChart2}
        color="bg-brand-blue/10 text-brand-blue"
      />
      <StatCard
        label="Opportunities"
        value={summary.total_opportunities}
        icon={Target}
        color="bg-brand-yellow/10 text-brand-yellow"
      />
      <StatCard
        label="Active Bots"
        value={`${summary.active_bots} / 4`}
        icon={Bot}
        color="bg-brand-purple/10 text-brand-purple"
      />
    </div>
  )
}
