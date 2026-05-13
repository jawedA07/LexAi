import { NavLink } from 'react-router-dom'
import { LayoutDashboard, FileText, BarChart3, Scale } from 'lucide-react'

const links = [
  { to: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/documents', icon: FileText,        label: 'Documents'  },
  { to: '/analytics', icon: BarChart3,       label: 'Analytics'  },
]

export default function Sidebar() {
  return (
    <aside className="w-60 flex-shrink-0 bg-navy-900 border-r border-navy-700 flex flex-col">
      {/* Logo */}
      <div className="p-5 border-b border-navy-700">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 bg-gold-500 rounded-lg flex items-center justify-center">
            <Scale size={20} className="text-navy-950" />
          </div>
          <div>
            <div className="font-bold text-slate-100 text-sm leading-tight">LexAI</div>
            <div className="text-xs text-slate-500">Pearson Specter Litt</div>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 p-3 space-y-1">
        {links.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-150 ${
                isActive
                  ? 'bg-gold-500/15 text-gold-400 border border-gold-500/20'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-navy-800'
              }`
            }
          >
            <Icon size={17} />
            {label}
          </NavLink>
        ))}
      </nav>

      {/* Footer */}
      <div className="p-4 border-t border-navy-700">
        <div className="text-xs text-slate-600 text-center">v1.0.0 · AI Engineer Assessment</div>
      </div>
    </aside>
  )
}
