import { useEffect, useState } from 'react'
import { Loader2, TrendingUp, Brain, Zap } from 'lucide-react'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar
} from 'recharts'
import StatsCard from '../components/StatsCard'
import { analyticsApi } from '../api/client'

const TYPE_COLORS = {
  tone:'#f59e0b', structure:'#6366f1', content:'#10b981', format:'#3b82f6', completeness:'#a78bfa', general:'#94a3b8'
}

export default function Analytics() {
  const [stats, setStats]   = useState(null)
  const [patterns, setPatterns] = useState([])
  const [improvement, setImprovement] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([
      analyticsApi.stats(),
      analyticsApi.patterns(),
      analyticsApi.improvement(),
    ]).then(([s, p, im]) => {
      setStats(s.data)
      setPatterns(p.data)
      setImprovement(im.data)
    }).finally(() => setLoading(false))
  }, [])

  if (loading) return (
    <div className="flex items-center justify-center h-full">
      <Loader2 size={32} className="text-gold-400 animate-spin" />
    </div>
  )

  const chartData = improvement.map(d => ({
    edit: `Edit ${d.edit_number}`,
    similarity: Math.round(d.similarity_score * 100),
    patterns: d.patterns_extracted,
  }))

  const patternTypeData = patterns.reduce((acc, p) => {
    const existing = acc.find(x => x.type === p.pattern_type)
    if (existing) existing.count += p.frequency
    else acc.push({ type: p.pattern_type, count: p.frequency })
    return acc
  }, [])

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-100">Analytics</h1>
        <p className="text-slate-500 text-sm mt-1">Improvement metrics and learned patterns</p>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatsCard label="Total Documents" value={stats?.total_documents} icon={undefined} color="gold" />
        <StatsCard label="Total Drafts"    value={stats?.total_drafts}    icon={undefined} color="blue" />
        <StatsCard label="Operator Edits"  value={stats?.total_edits}     icon={undefined} color="green" />
        <StatsCard label="Learned Patterns" value={stats?.total_patterns} icon={Brain}     color="purple"
          sub={stats?.avg_similarity_score
            ? `Avg draft quality: ${(stats.avg_similarity_score * 100).toFixed(0)}%`
            : 'No edits yet'}
        />
      </div>

      <div className="grid lg:grid-cols-2 gap-6 mb-6">
        {/* Improvement Over Time */}
        <div className="card p-5">
          <div className="flex items-center gap-2 mb-4">
            <TrendingUp size={16} className="text-gold-400" />
            <h2 className="font-semibold text-slate-200 text-sm">Draft Quality Over Time</h2>
          </div>
          {chartData.length === 0 ? (
            <div className="h-40 flex items-center justify-center text-slate-500 text-sm">
              Submit operator edits to see improvement trends
            </div>
          ) : (
            <ResponsiveContainer width="100%" height={200}>
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e1b4b" />
                <XAxis dataKey="edit" tick={{ fill: '#64748b', fontSize: 11 }} />
                <YAxis tick={{ fill: '#64748b', fontSize: 11 }} domain={[0, 100]} unit="%" />
                <Tooltip
                  contentStyle={{ background: '#0f0e2e', border: '1px solid #4338ca', borderRadius: '8px', color: '#e0e9ff' }}
                  formatter={v => [`${v}%`, 'Similarity']}
                />
                <Line type="monotone" dataKey="similarity" stroke="#f59e0b" strokeWidth={2}
                  dot={{ fill: '#f59e0b', r: 4 }} />
              </LineChart>
            </ResponsiveContainer>
          )}
        </div>

        {/* Pattern Types */}
        <div className="card p-5">
          <div className="flex items-center gap-2 mb-4">
            <Brain size={16} className="text-gold-400" />
            <h2 className="font-semibold text-slate-200 text-sm">Pattern Types</h2>
          </div>
          {patternTypeData.length === 0 ? (
            <div className="h-40 flex items-center justify-center text-slate-500 text-sm">No patterns learned yet</div>
          ) : (
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={patternTypeData} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#1e1b4b" />
                <XAxis type="number" tick={{ fill: '#64748b', fontSize: 11 }} />
                <YAxis dataKey="type" type="category" tick={{ fill: '#64748b', fontSize: 11 }} width={80} />
                <Tooltip contentStyle={{ background: '#0f0e2e', border: '1px solid #4338ca', borderRadius: '8px', color: '#e0e9ff' }} />
                <Bar dataKey="count" fill="#f59e0b" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* Learned Patterns Table */}
      <div className="card p-5">
        <div className="flex items-center gap-2 mb-4">
          <Zap size={16} className="text-gold-400" />
          <h2 className="font-semibold text-slate-200 text-sm">Learned Patterns ({patterns.length})</h2>
        </div>
        {patterns.length === 0 ? (
          <p className="text-slate-500 text-sm text-center py-6">
            No patterns yet. Generate drafts, edit them, and patterns will be learned automatically.
          </p>
        ) : (
          <div className="space-y-2">
            {patterns.map(p => (
              <div key={p.id} className="bg-navy-800 rounded-lg p-3 flex items-start gap-3">
                <span style={{ color: TYPE_COLORS[p.pattern_type] || '#94a3b8' }}
                  className="badge text-xs flex-shrink-0 mt-0.5"
                  style={{ background: 'transparent', border: `1px solid ${TYPE_COLORS[p.pattern_type] || '#94a3b8'}33`, color: TYPE_COLORS[p.pattern_type] || '#94a3b8' }}>
                  {p.pattern_type}
                </span>
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-slate-300">{p.description}</p>
                  <div className="flex items-center gap-3 mt-1">
                    <span className="text-xs text-slate-600">Seen {p.frequency}×</span>
                    <div className="flex items-center gap-1">
                      <div className="w-20 h-1 bg-navy-700 rounded-full">
                        <div className="h-full bg-gold-500 rounded-full" style={{ width: `${p.impact_score * 100}%` }} />
                      </div>
                      <span className="text-xs text-slate-600">{Math.round(p.impact_score * 100)}% impact</span>
                    </div>
                    <span className="badge badge-gray text-xs">{p.draft_type.replace('_', ' ')}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
