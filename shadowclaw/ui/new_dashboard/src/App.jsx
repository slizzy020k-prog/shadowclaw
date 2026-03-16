import React, { useState, useEffect } from 'react';
import { 
  Shield, Terminal, Zap, Activity, Users, 
  Settings, Database, Search, Target, Ghost 
} from 'lucide-react';
import { 
  LineChart, Line, XAxis, YAxis, CartesianGrid, 
  Tooltip, ResponsiveContainer, AreaChart, Area 
} from 'recharts';
import { motion, AnimatePresence } from 'framer-motion';

const MOCK_STATS = [
  { label: 'Uptime', value: '99.9%', icon: Zap },
  { label: 'Success Rate', value: '87.4%', icon: Target },
  { label: 'Token Usage', value: '1.2M', icon: Database },
  { label: 'Swarm Nodes', value: '4 Active', icon: Users },
];

const MOCK_CHART_DATA = [
  { time: '09:00', tokens: 400, success: 80 },
  { time: '10:00', tokens: 300, success: 90 },
  { time: '11:00', tokens: 900, success: 70 },
  { time: '12:00', tokens: 500, success: 85 },
  { time: '13:00', tokens: 700, success: 95 },
];

const LogEntry = ({ entry }) => (
  <motion.div 
    initial={{ opacity: 0, x: -10 }}
    animate={{ opacity: 1, x: 0 }}
    className="log-entry"
  >
    <span className="text-secondary">[{new Date().toLocaleTimeString()}]</span> {entry}
  </motion.div>
);

export default function App() {
  const [logs, setLogs] = useState(['Initializing ShadowClaw Core...', 'Awakening Swarm Orchestrator...', 'Nexus established on port 8000.']);
  const [activeTab, setActiveTab] = useState('Overview');

  // Simulate real-time logs
  useEffect(() => {
    const interval = setInterval(() => {
      const messages = [
        'Scout detected open port 80 on target.',
        'Ghost applying stealth evasion techniques.',
        'Infiltrator analyzing vulnerable service.',
        'Swarm Heartbeat check: OK.',
        'Token budget check: WITHIN LIMIT.'
      ];
      setLogs(prev => [...prev.slice(-100), messages[Math.floor(Math.random() * messages.length)]]);
    }, 5000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="dashboard">
      <aside className="sidebar">
        <div className="flex items-center gap-3 mb-8">
          <Ghost size={40} color="#00ff41" />
          <h1 className="text-2xl font-bold tracking-tighter">SHADOW<span style={{color: '#bc13fe'}}>CLAW</span></h1>
        </div>
        
        <nav className="flex flex-col gap-4">
          {['Overview', 'Missions', 'Swarm', 'Memory', 'Settings'].map(tab => (
            <button 
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`flex items-center gap-3 p-3 rounded-lg transition-all ${activeTab === tab ? 'bg-accent-color/10 border border-accent-color/30 text-accent-color' : 'hover:bg-white/5'}`}
            >
              {tab === 'Overview' && <Activity size={20} />}
              {tab === 'Missions' && <Target size={20} />}
              {tab === 'Swarm' && <Users size={20} />}
              {tab === 'Memory' && <Database size={20} />}
              {tab === 'Settings' && <Settings size={20} />}
              {tab}
            </button>
          ))}
        </nav>

        <div className="mt-auto p-4 bg-accent-color/5 rounded-xl border border-accent-color/10">
          <div className="text-xs text-secondary uppercase mb-2">Neural Status</div>
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 rounded-full bg-accent-color shadow-[0_0_8px_#00ff41]"></div>
            <span className="text-sm">Cognitive Loop Active</span>
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="header">
          <h2 className="text-3xl font-bold">{activeTab}</h2>
          <div className="flex gap-4">
            <button className="flex items-center gap-2 bg-white/5 hover:bg-white/10 px-4 py-2 rounded-lg border border-white/10">
              <Terminal size={18} />
              Open CLI
            </button>
            <button className="bg-accent-color text-black font-bold px-6 py-2 rounded-lg hover:scale-105 active:scale-95 transition-all">
              NEW MISSION
            </button>
          </div>
        </header>

        <div className="stats-grid">
          {MOCK_STATS.map(stat => (
            <motion.div 
              whileHover={{ y: -5 }}
              key={stat.label} 
              className="card"
            >
              <div className="flex justify-between items-start mb-4">
                <span className="text-secondary text-sm uppercase tracking-wider">{stat.label}</span>
                <stat.icon size={20} className="text-accent-color" />
              </div>
              <div className="stat-value">{stat.value}</div>
            </motion.div>
          ))}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          <div className="card">
            <h3 className="text-lg font-bold mb-6 flex items-center gap-2">
              <Activity size={20} className="text-secondary-accent" />
              Intelligence Throughput
            </h3>
            <div style={{ width: '100%', height: 250 }}>
              <ResponsiveContainer>
                <AreaChart data={MOCK_CHART_DATA}>
                  <defs>
                    <linearGradient id="colorTokens" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#bc13fe" stopOpacity={0.3}/>
                      <stop offset="95%" stopColor="#bc13fe" stopOpacity={0}/>
                    </linearGradient>
                  </defs>
                  <Tooltip 
                    contentStyle={{ background: '#111', border: '1px solid #444', borderRadius: '8px' }}
                    itemStyle={{ color: '#fff' }}
                  />
                  <Area type="monotone" dataKey="tokens" stroke="#bc13fe" fillOpacity={1} fill="url(#colorTokens)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="card flex flex-col">
            <h3 className="text-lg font-bold mb-6 flex items-center gap-2">
              <Terminal size={20} className="text-accent-color" />
              Neural Stream
            </h3>
            <div className="log-viewer bg-black/40">
              {logs.map((log, i) => (
                <LogEntry key={i} entry={log} />
              ))}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
