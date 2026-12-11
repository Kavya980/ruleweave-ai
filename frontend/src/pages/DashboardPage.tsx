
import {
  ArrowDownRight,
  ArrowRight,
  ArrowUpRight,
  BellRing,
  Bot,
  CalendarClock,
  CheckCircle2,
  ChevronRight,
  CircleAlert,
  FileDiff,
  FileText,
  Globe2,
  Plus,
  Radar,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  Zap
} from 'lucide-react';

import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis
} from 'recharts';

import { Link } from 'react-router-dom';
import { useEffect, useState } from 'react';
import { api } from '../lib/api';

const trend = [
  { m: 'Jan', v: 18 },
  { m: 'Feb', v: 24 },
  { m: 'Mar', v: 21 },
  { m: 'Apr', v: 35 },
  { m: 'May', v: 31 },
  { m: 'Jun', v: 46 },
  { m: 'Jul', v: 42 },
  { m: 'Aug', v: 58 },
  { m: 'Sep', v: 51 },
  { m: 'Oct', v: 67 },
  { m: 'Nov', v: 61 },
  { m: 'Dec', v: 78 }
];

const activity = [
  {
    tag: 'FINANCE',
    color: 'violet',
    title: 'Revised MSME Credit Guarantee Framework',
    desc: 'Ministry of Finance · Modified eligibility threshold',
    time: '18 min ago',
    severity: 'High'
  },
  {
    tag: 'ENVIRONMENT',
    color: 'green',
    title: 'Plastic Waste Management Rules — Amendment',
    desc: 'MoEFCC · New compliance clause detected',
    time: '1 hr ago',
    severity: 'Medium'
  },
  {
    tag: 'EDUCATION',
    color: 'blue',
    title: 'National Scholarship Portal Guidelines 2026',
    desc: 'Ministry of Education · Deadline updated',
    time: '3 hrs ago',
    severity: 'High'
  }
];

export function DashboardPage() {
  const [summary, setSummary] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    api.get('/dashboard/summary')
      .then(response => {
        setSummary(response.data);
      })
      .catch(error => {
        setError(
          error.response?.data?.detail ||
          'Failed to load dashboard data'
        );
      })
      .finally(() => {
        setLoading(false);
      });
  }, []);

  return (
    <div className="dashboard-page">

      <div className="welcome-row">
        <div>
          <div className="eyebrow">
            <span className="eyebrow-dot" />
            MONDAY, 07 DECEMBER 2026
          </div>

          <h1>Your policy landscape, <em>in focus.</em></h1>

          <p className="page-subtitle">
            Good afternoon, Kavya. Here’s what’s happening across the policies you follow.
          </p>
        </div>

        <Link className="primary-btn" to="/app/explorer">
          <Plus size={16} /> Explore policies
        </Link>
      </div>

      <div className="hero-insight">
        <div className="hero-orb orb-one" />
        <div className="hero-orb orb-two" />

        <div className="hero-copy">
          <div className="hero-kicker">
            <Sparkles size={14} /> YOUR DAILY INTELLIGENCE BRIEF
          </div>

          <h2>
            3 important changes need<br />
            your attention today.
          </h2>

          <p>
            Our monitoring network reviewed 126 sources overnight and found updates across 3 of your interest areas.
          </p>

          <Link to="/app/feed" className="hero-link">
            Review your briefing <ArrowRight size={15} />
          </Link>
        </div>

        <div className="hero-metric">
          <div className="hero-ring">
            <span>94<small>%</small></span>
          </div>

          <small>RELEVANCE SCORE</small>
          <b>High signal quality</b>

          <span className="hero-metric-note">
            <CheckCircle2 size={13} /> 2 sources verified
          </span>
        </div>
      </div>

      {error && (
        <p role="alert" className="error-message">
          {error}
        </p>
      )}

      <div className="stats-grid">
        <Stat
          icon={FileText}
          label="Policies tracked"
          value={summary ? String(summary.policies_monitored) : loading ? '...' : '0'}
          change={loading ? 'Loading' : 'Live'}
          detail="Total monitored policies"
        />

        <Stat
          icon={FileDiff}
          label="Changes detected"
          value={summary ? String(summary.detected_changes) : loading ? '...' : '0'}
          change={loading ? 'Loading' : 'Live'}
          detail="Total detected changes"
        />

        <Stat
          icon={ShieldCheck}
          label="Saved policies"
          value={summary ? String(summary.saved_policies) : loading ? '...' : '0'}
          change={loading ? 'Loading' : 'Live'}
          detail="Your saved policies"
        />

        <Stat
          icon={BellRing}
          label="Unread alerts"
          value={summary ? String(summary.unread_notifications) : loading ? '...' : '0'}
          change={loading ? 'Loading' : 'Live'}
          detail="Awaiting your review"
        />
      </div>

      <div className="dashboard-grid">

        <section className="panel trend-panel">
          <div className="panel-heading">
            <div>
              <div className="section-kicker">ACTIVITY OVERVIEW</div>
              <h3>Policy change activity</h3>
              <p>Detected changes across your monitored categories</p>
            </div>

            <button className="select-pill">
              Last 12 months <ChevronRight size={13} />
            </button>
          </div>

          <div className="chart-legend">
            <span><i /> Detected changes</span>
            <b>+18.6% <ArrowUpRight size={13} /></b>
          </div>

          <div className="chart-area">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart
                data={trend}
                margin={{ top: 12, right: 8, left: -22, bottom: 0 }}
              >
                <defs>
                  <linearGradient id="trendFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#8c70e8" stopOpacity={0.25} />
                    <stop offset="100%" stopColor="#8c70e8" stopOpacity={0} />
                  </linearGradient>
                </defs>

                <CartesianGrid stroke="#eeedf3" vertical={false} />

                <XAxis
                  dataKey="m"
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: '#9995a8', fontSize: 11 }}
                  dy={9}
                />

                <Tooltip
                  contentStyle={{
                    border: '1px solid #eeeaf5',
                    borderRadius: 12,
                    fontSize: 12
                  }}
                />

                <Area
                  type="monotone"
                  dataKey="v"
                  stroke="#8c70e8"
                  strokeWidth={2.5}
                  fill="url(#trendFill)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="panel category-panel">
          <div className="panel-heading">
            <div>
              <div className="section-kicker">YOUR WATCHLIST</div>
              <h3>Interest coverage</h3>
              <p>Categories you’re keeping an eye on</p>
            </div>

            <Link to="/app/interests" className="text-link">
              Manage <ArrowUpRight size={13} />
            </Link>
          </div>

          <div className="coverage-list">
            <Coverage name="Finance & taxation" count="248 policies" pct={82} color="purple" />
            <Coverage name="Education & skills" count="186 policies" pct={68} color="blue" />
            <Coverage name="Environment" count="143 policies" pct={54} color="green" />
            <Coverage name="Technology & data" count="96 policies" pct={42} color="orange" />
          </div>

          <Link to="/app/explorer" className="subtle-link">
            Browse all categories <ArrowRight size={14} />
          </Link>
        </section>

      </div>

      <div className="dashboard-grid lower-grid">

        <section className="panel activity-panel">
          <div className="panel-heading">
            <div>
              <div className="section-kicker">LATEST SIGNALS</div>
              <h3>Recent policy updates</h3>
              <p>New intelligence from your monitored sources</p>
            </div>

            <Link to="/app/feed" className="text-link">
              View all <ArrowUpRight size={13} />
            </Link>
          </div>

          <div className="activity-list">
            {activity.map(a => (
              <div className="activity-item" key={a.title}>
                <div className={'activity-icon ' + a.color}>
                  <FileDiff size={17} />
                </div>

                <div className="activity-content">
                  <div className="activity-meta">
                    <span className={'tag ' + a.color}>{a.tag}</span>
                    <span className="activity-time">{a.time}</span>
                  </div>

                  <b>{a.title}</b>
                  <p>{a.desc}</p>
                </div>

                <span className={'severity ' + (a.severity === 'High' ? 'high' : 'medium')}>
                  {a.severity}
                </span>

                <ChevronRight className="activity-chevron" size={16} />
              </div>
            ))}
          </div>
        </section>

        <section className="panel system-panel">
          <div className="panel-heading">
            <div>
              <div className="section-kicker">AUTOMATION STATUS</div>
              <h3>Your intelligence network</h3>
              <p>Live operational overview</p>
            </div>

            <span className="live-pill"><i /> LIVE</span>
          </div>

          <div className="system-score">
            <div>
              <b>All systems</b>
              <small>Running smoothly</small>
            </div>
            <strong>98.4<span>%</span></strong>
          </div>

          <div className="system-row">
            <span><Radar size={15} /> Active sources</span>
            <b>126 / 130 <i className="good-check"><CheckCircle2 size={13} /></i></b>
          </div>

          <div className="system-row">
            <span><Bot size={15} /> Agent workflows</span>
            <b>7 active <i className="good-check"><CheckCircle2 size={13} /></i></b>
          </div>

          <div className="system-row">
            <span><CalendarClock size={15} /> Next scan</span>
            <b>In 14 minutes</b>
          </div>

          <div className="system-row">
            <span><Globe2 size={15} /> Source health</span>
            <b className="green-text">Healthy</b>
          </div>

          <Link to="/app/agents" className="system-link">
            Open agent studio <ArrowRight size={14} />
          </Link>
        </section>

      </div>

      <div className="bottom-callout">
        <div className="callout-icon">
          <Zap size={19} />
        </div>

        <div>
          <b>Make your intelligence more relevant</b>
          <p>
            Fine-tune your topics, regions and alert priorities to see the updates that matter most.
          </p>
        </div>

        <Link to="/app/interests">
          Personalise workspace <ArrowRight size={14} />
        </Link>
      </div>

    </div>
  );
}

function Stat({
  icon: Icon,
  label,
  value,
  change,
  detail
}: {
  icon: any;
  label: string;
  value: string;
  change: string;
  detail: string;
}) {
  return (
    <div className="stat-card">
      <div className="stat-top">
        <span>{label}</span>
        <div><Icon size={17} /></div>
      </div>

      <div className="stat-bottom">
        <strong>{value}</strong>
        <span className="stat-change">
          <TrendingUp size={12} /> {change}
        </span>
      </div>

      <small>{detail}</small>
    </div>
  );
}

function Coverage({
  name,
  count,
  pct,
  color
}: {
  name: string;
  count: string;
  pct: number;
  color: string;
}) {
  return (
    <div className="coverage-item">
      <div className="coverage-top">
        <b>{name}</b>
        <span>{count}</span>
      </div>

      <div className="progress-track">
        <i className={color} style={{ width: pct + '%' }} />
      </div>
    </div>
  );
}
