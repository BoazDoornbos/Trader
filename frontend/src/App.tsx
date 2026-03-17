import { useState, useCallback } from 'react'
import { useWebSocket } from './hooks/useWebSocket'
import { BotState, DashboardSummary, Opportunity, Trade, WSMessage } from './types'
import Header from './components/Header'
import BotCard from './components/BotCard'
import OpportunityFeed from './components/OpportunityFeed'
import TradeHistory from './components/TradeHistory'
import PnLChart from './components/PnLChart'
import SummaryBar from './components/SummaryBar'

const WS_URL =
  typeof window !== 'undefined'
    ? `${window.location.protocol === 'https:' ? 'wss' : 'ws'}://${window.location.host}/ws`
    : 'ws://localhost:8000/ws'

const BOT_ORDER = ['yes_no_bot', 'multi_outcome_bot', 'cross_market_bot', 'market_maker_bot']

export default function App() {
  const [bots, setBots] = useState<Record<string, BotState>>({})
  const [summary, setSummary] = useState<DashboardSummary>({
    total_pnl: 0,
    total_trades: 0,
    total_opportunities: 0,
    active_bots: 0,
    is_demo: true,
  })
  const [opportunities, setOpportunities] = useState<Array<Opportunity & { bot_id: string }>>([])
  const [trades, setTrades] = useState<Array<Trade>>([])

  const handleMessage = useCallback((msg: WSMessage) => {
    if (msg.type === 'full_state') {
      setBots(msg.bots)
      setSummary(msg.summary)
    } else if (msg.type === 'bot_update') {
      setBots((prev) => ({ ...prev, [msg.bot.bot_id]: msg.bot }))
      // Recalculate summary
      setSummary((prev) => {
        const allBots = { ...prev }
        return prev
      })
    } else if (msg.type === 'new_opportunity') {
      setOpportunities((prev) => [
        { ...msg.opportunity, bot_id: msg.bot_id },
        ...prev.slice(0, 99),
      ])
    } else if (msg.type === 'new_trade') {
      setTrades((prev) => [msg.trade, ...prev.slice(0, 99)])
    }
  }, [])

  const { connected } = useWebSocket(WS_URL, handleMessage)

  // Compute summary from live bot states
  const liveSummary: DashboardSummary = {
    total_pnl: Object.values(bots).reduce((s, b) => s + b.total_pnl, 0),
    total_trades: Object.values(bots).reduce((s, b) => s + b.total_trades, 0),
    total_opportunities: Object.values(bots).reduce((s, b) => s + b.total_opportunities, 0),
    active_bots: Object.values(bots).filter((b) => b.status !== 'stopped').length,
    is_demo: Object.values(bots).some((b) => b.is_demo),
  }

  const orderedBots = BOT_ORDER.map((id) => bots[id]).filter(Boolean)

  return (
    <div className="min-h-screen bg-dark-900 text-gray-100">
      <Header connected={connected} isDemo={liveSummary.is_demo} />

      <main className="max-w-[1600px] mx-auto px-4 py-6 space-y-6">
        {/* Summary bar */}
        <SummaryBar summary={liveSummary} />

        {/* 4 Bot Cards - 2x2 grid */}
        <section>
          <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-widest mb-3">
            Active Bots
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {orderedBots.length > 0
              ? orderedBots.map((bot) => <BotCard key={bot.bot_id} bot={bot} />)
              : BOT_ORDER.map((id) => <BotCard key={id} bot={null} botId={id} />)}
          </div>
        </section>

        {/* PnL Chart + Opportunity Feed */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <div className="lg:col-span-2">
            <PnLChart bots={Object.values(bots)} />
          </div>
          <div>
            <OpportunityFeed opportunities={opportunities} />
          </div>
        </div>

        {/* Trade History */}
        <TradeHistory trades={trades} />
      </main>
    </div>
  )
}
