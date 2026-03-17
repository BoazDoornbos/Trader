import { Activity, Wifi, WifiOff, AlertCircle } from 'lucide-react'

interface Props {
  connected: boolean
  isDemo: boolean
}

export default function Header({ connected, isDemo }: Props) {
  return (
    <header className="bg-dark-800 border-b border-dark-600 sticky top-0 z-50">
      <div className="max-w-[1600px] mx-auto px-4 py-3 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2">
            <Activity className="w-5 h-5 text-brand-green" />
            <span className="font-bold text-white text-lg">Polymarket Arb</span>
          </div>
          <span className="text-dark-500 text-xl select-none">|</span>
          <span className="text-gray-400 text-sm">4-Bot Arbitrage Dashboard</span>
        </div>

        <div className="flex items-center gap-3">
          {isDemo && (
            <div className="flex items-center gap-1.5 bg-brand-yellow/10 text-brand-yellow border border-brand-yellow/20 px-3 py-1 rounded-full text-xs font-medium">
              <AlertCircle className="w-3.5 h-3.5" />
              Demo Mode
            </div>
          )}
          <div
            className={`flex items-center gap-1.5 text-xs font-medium px-3 py-1 rounded-full border ${
              connected
                ? 'bg-brand-green/10 text-brand-green border-brand-green/20'
                : 'bg-brand-red/10 text-brand-red border-brand-red/20'
            }`}
          >
            {connected ? <Wifi className="w-3.5 h-3.5" /> : <WifiOff className="w-3.5 h-3.5" />}
            {connected ? 'Live' : 'Reconnecting...'}
          </div>
        </div>
      </div>
    </header>
  )
}
