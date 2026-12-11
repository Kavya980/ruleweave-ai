
import { useEffect, useMemo, useState } from 'react';
import { api } from '../lib/api';
import { useLocation } from 'react-router-dom';
import {
  AlertCircle, ArrowDownUp, ArrowRight, ArrowUpRight, Bot,
  Check, CheckCircle2, CircleHelp, Download, FileSearch,
  FileText, Filter, Globe2, Layers3, Plus, RefreshCw,
  Search, ShieldCheck, Sparkles, X
} from 'lucide-react';

type Config = {
  title: string;
  eyebrow: string;
  desc: string;
  action: string;
  tabs: string[];
  intro: string;
  items: LiveItem[];
};

type LiveItem = {
  id?: string;
  name: string;
  meta: string;
  status: string;
  detail: string;
  tag: string;
};

const previewItem = (
  name: string,
  meta: string,
  status: string,
  detail: string,
  tag: string
): LiveItem => ({ name, meta, status, detail, tag });

const previewConfig = (
  title: string,
  eyebrow: string,
  desc: string,
  action: string,
  intro: string,
  tabs: string[],
  items: LiveItem[] = []
): Config => ({
  title, eyebrow, desc, action, intro, tabs, items
});

const configs: Record<string, Config> = {
  feed: previewConfig(
    'Your intelligence feed', 'PERSONALISED INTELLIGENCE',
    'A focused stream of policy developments ranked by your interests and relevance.',
    'Manage interests', 'Your latest signals',
    ['All updates', 'High priority', 'Following', 'Read later'],
    [
      previewItem('MSME Credit Guarantee Scheme', 'Finance · Preview', 'Preview', 'Sample policy update.', 'FINANCE'),
      previewItem('National Education Policy', 'Education · Preview', 'Preview', 'Sample education update.', 'EDUCATION')
    ]
  ),
  explorer: previewConfig(
    'Policy explorer', 'DISCOVER & RESEARCH',
    'Search and explore policy documents stored in your database.',
    'Advanced search', 'Explore policy library',
    ['All policies', 'Recently added', 'Trending', 'Bookmarked']
  ),
  impact: previewConfig(
    'Impact analysis', 'UNDERSTAND THE CONSEQUENCES',
    'Understand the implications of policy amendments.',
    'Generate impact report', 'Recent impact assessments',
    ['All analyses', 'High impact', 'Needs review', 'Completed']
  ),
  agents: previewConfig(
    'AI agent studio', 'AUTONOMOUS WORKFLOWS',
    'Observe specialised agents and workflow execution.',
    'Run workflow', 'Your agent workforce',
    ['Agent overview', 'Workflow runs', 'Execution logs', 'Configuration'],
    [
      previewItem('Monitoring agent', 'Source discovery', 'Preview', 'Agent workflow overview.', 'MONITOR'),
      previewItem('Extraction agent', 'Document processing', 'Preview', 'Document extraction overview.', 'EXTRACT'),
      previewItem('Comparison agent', 'Version comparison', 'Preview', 'Policy comparison overview.', 'COMPARE')
    ]
  ),
  knowledge: previewConfig(
    'Knowledge & RAG workspace', 'EVIDENCE-BASED QUESTION ANSWERING',
    'Search indexed policy documents and inspect supporting evidence.',
    'Ask a policy question', 'Knowledge base documents',
    ['Ask a question', 'Semantic search', 'Indexed documents', 'Retrieval history']
  ),
  sources: previewConfig(
    'Official source registry', 'TRUSTED INFORMATION NETWORK',
    'Manage trusted websites, RSS feeds and document repositories.',
    'Add source', 'Connected information sources',
    ['All sources', 'Healthy', 'Needs attention', 'Departments']
  ),
  monitoring: previewConfig(
    'Monitoring operations', 'SCHEDULED DISCOVERY',
    'Track ingestion activity and monitoring execution history.',
    'Create monitoring job', 'Monitoring runs',
    ['Job overview', 'Schedules', 'Run history', 'Failures']
  ),
  archives: previewConfig(
    'Policy archives', 'YOUR HISTORICAL RECORD',
    'Explore previously ingested policy documents and historical records.',
    'Browse archive', 'Archived policies',
    ['All records', 'By department', 'By year', 'Recently archived']
  ),
  versions: previewConfig(
    'Policy version history', 'IMMUTABLE DOCUMENT TIMELINE',
    'Trace available versions and compare policy revisions.',
    'Compare versions', 'Recently versioned policies',
    ['Version timeline', 'Recent changes', 'Document hashes', 'Archived versions']
  ),
  notifications: previewConfig(
    'Notification centre', 'STAY A STEP AHEAD',
    'Your personalised alerts and delivery history.',
    'Notification settings', 'Recent notifications',
    ['All notifications', 'Unread', 'High priority', 'Saved']
  ),
  saved: previewConfig(
    'Saved policies', 'YOUR RESEARCH LIBRARY',
    'Keep important policies and changes close at hand.',
    'Find policies', 'Your saved policies',
    ['All saved', 'Policies', 'Changes', 'Collections']
  ),
  interests: previewConfig(
    'Your interests & preferences', 'MAKE INTELLIGENCE PERSONAL',
    'Manage the topics that shape relevance ranking and alerts.',
    'Save preferences', 'Your followed topics',
    ['Topics & keywords', 'Regions', 'Alert preferences', 'Relevance tuning']
  ),
  reports: previewConfig(
    'Intelligence reports', 'TURN SIGNALS INTO DECISIONS',
    'Create and review structured policy intelligence reports.',
    'Create report', 'Recent reports',
    ['All reports', 'Impact reports', 'Change reports', 'Scheduled']
  ),
  profile: previewConfig(
    'Your profile', 'ACCOUNT & IDENTITY',
    'Manage your personal information and account security.',
    'Edit profile', 'Account overview',
    ['Personal details', 'Security', 'Sessions', 'Connected accounts']
  ),
  settings: previewConfig(
    'Workspace settings', 'CONFIGURE YOUR EXPERIENCE',
    'Control application preferences and notification delivery.',
    'Save settings', 'Workspace configuration',
    ['General', 'Notifications', 'Privacy & security', 'Integrations']
  ),
  admin: previewConfig(
    'Admin control centre', 'SYSTEM GOVERNANCE',
    'Operational view for user access, source health and auditability.',
    'Open user management', 'Administration activity',
    ['System overview', 'Users & roles', 'Audit logs', 'Manual review']
  ),
  verification: previewConfig(
    'Evidence & verification', 'TRUST EVERY FINDING',
    'Inspect evidence and verification outcomes.',
    'Open review queue', 'Verification records',
    ['Verification queue', 'Verified findings', 'Evidence library', 'Review history']
  )
};

const liveEndpoints: Record<string, string> = {
  notifications: '/notifications',
  saved: '/saved-policies',
  interests: '/interests',
  reports: '/reports',
  sources: '/sources',
  monitoring: '/monitoring/runs'
};

function getArray(data: any): any[] {
  if (Array.isArray(data)) return data;

  const possibleKeys = [
    'items', 'data', 'results', 'notifications',
    'policies', 'reports', 'sources', 'runs', 'interests'
  ];

  for (const key of possibleKeys) {
    if (Array.isArray(data?.[key])) return data[key];
  }

  return [];
}

function toLiveItems(rows: any[]): LiveItem[] {
  return rows.map((r) => {
    const title =
      r.title ||
      r.name ||
      r.policy?.title ||
      r.source_name ||
      r.event_type ||
      'Untitled record';

    const date = r.created_at || r.updated_at || r.detected_at;

    return {
      id: r.id || r.policy_id,
      name: title,
      meta: [
        r.department || r.issuing_authority || r.category || '',
        date ? new Date(date).toLocaleString('en-IN') : ''
      ].filter(Boolean).join(' · ') || 'Date unavailable',
      status: r.status || (r.is_read === false ? 'Unread' : 'Available'),
      detail:
        r.summary ||
        r.description ||
        r.message ||
        r.detail ||
        r.source_url ||
        'No additional details available.',
      tag: String(
        r.category || r.report_type || r.connector_type || 'GENERAL'
      ).toUpperCase()
    };
  });
}

export function WorkspacePage() {
  const path = useLocation().pathname.split('/').pop() || 'feed';
  const c = configs[path] || configs.feed;

  const isExplorer = path === 'explorer';
  const isLiveSection = Boolean(liveEndpoints[path]);

  const [tab, setTab] = useState(c.tabs[0]);
  const [query, setQuery] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [toast, setToast] = useState('');

  const [policies, setPolicies] = useState<any[]>([]);
  const [liveItems, setLiveItems] = useState<LiveItem[]>([]);

  const [loading, setLoading] = useState(false);
  const [apiError, setApiError] = useState('');

  const [liveLoading, setLiveLoading] = useState(false);
  const [liveError, setLiveError] = useState('');

  const [modalName, setModalName] = useState('');

  const announce = (message: string) => {
    setToast(message);
    window.setTimeout(() => setToast(''), 2600);
  };

  const loadExplorer = async () => {
    try {
      setLoading(true);
      setApiError('');

      const response = await api.get('/policies');
      setPolicies(getArray(response.data));
    } catch (error: any) {
      setApiError(
        error.response?.data?.detail || 'Unable to load policies.'
      );
    } finally {
      setLoading(false);
    }
  };

  const loadLiveData = async () => {
    const endpoint = liveEndpoints[path];
    if (!endpoint) return;

    try {
      setLiveLoading(true);
      setLiveError('');

      const response = await api.get(endpoint);
      setLiveItems(toLiveItems(getArray(response.data)));
    } catch (error: any) {
      setLiveError(
        error.response?.data?.detail ||
        `Unable to load ${path}. Please try again.`
      );
    } finally {
      setLiveLoading(false);
    }
  };

  useEffect(() => {
    setTab(c.tabs[0]);
    setQuery('');
    setPolicies([]);
    setLiveItems([]);
  }, [path]);

  useEffect(() => {
    if (isExplorer) loadExplorer();
  }, [isExplorer]);

  useEffect(() => {
    if (isLiveSection) loadLiveData();
  }, [path, isLiveSection]);

  const explorerItems = useMemo(() => {
    return policies.map((p) => ({
      id: p.id,
      name: p.title || 'Untitled policy',
      meta: [
        p.department || p.issuing_authority || 'Department unavailable',
        p.updated_at
          ? new Date(p.updated_at).toLocaleDateString('en-IN')
          : 'Date unavailable'
      ].join(' · '),
      status: 'Tracked',
      detail: p.summary || 'No policy summary available.',
      tag: String(p.category || 'GENERAL').toUpperCase()
    }));
  }, [policies]);

  const displayItems = isExplorer
    ? explorerItems
    : isLiveSection
      ? liveItems
      : c.items;

  const filtered = useMemo(() => {
    let result = displayItems.filter((item) =>
      `${item.name} ${item.meta} ${item.tag} ${item.detail}`
        .toLowerCase()
        .includes(query.toLowerCase())
    );

    if (path === 'notifications') {
      if (tab === 'Unread') {
        result = result.filter((item) =>
          item.status.toLowerCase().includes('unread')
        );
      }
      if (tab === 'High priority') {
        result = result.filter((item) =>
          item.tag.includes('HIGH') ||
          item.status.toLowerCase().includes('high')
        );
      }
    }

    return result;
  }, [displayItems, query, tab, path]);

  const markAsRead = async (item: LiveItem) => {
    if (!item.id) {
      announce('Notification ID is unavailable.');
      return;
    }

    try {
      await api.patch(`/notifications/${item.id}/read`);

      setLiveItems((previous) =>
        previous.map((record) =>
          record.id === item.id
            ? { ...record, status: 'Read' }
            : record
        )
      );

      announce('Notification marked as read.');
    } catch (error: any) {
      announce(
        error.response?.data?.detail || 'Unable to update notification.'
      );
    }
  };

  const removeSavedPolicy = async (item: LiveItem) => {
    if (!item.id) {
      announce('Policy ID is unavailable.');
      return;
    }

    try {
      await api.delete(`/saved-policies/${item.id}`);
      setLiveItems((previous) =>
        previous.filter((record) => record.id !== item.id)
      );
      announce('Removed from saved policies.');
    } catch (error: any) {
      announce(
        error.response?.data?.detail || 'Unable to remove saved policy.'
      );
    }
  };

  const createReport = async () => {
    if (!modalName.trim()) {
      announce('Please enter a report title.');
      return;
    }

    try {
      await api.post('/reports', {
        title: modalName.trim(),
        report_type: 'policy_digest'
      });

      setShowModal(false);
      setModalName('');
      announce('Report created successfully.');
      await loadLiveData();
    } catch (error: any) {
      announce(
        error.response?.data?.detail || 'Unable to create report.'
      );
    }
  };

  const departmentsCount = new Set(
    policies.map((p) => p.department).filter(Boolean)
  ).size;

  const addedThisMonth = policies.filter((p) => {
    if (!p.updated_at) return false;
    const date = new Date(p.updated_at);
    const now = new Date();

    return (
      date.getMonth() === now.getMonth() &&
      date.getFullYear() === now.getFullYear()
    );
  }).length;

  const displayStats: [string, string, string][] = isExplorer
    ? [
        ['Database policies', String(policies.length), 'Live records'],
        ['Added this month', String(addedThisMonth), 'Based on update date'],
        ['Departments', String(departmentsCount), 'Represented in database']
      ]
    : isLiveSection
      ? [
          ['Live records', String(liveItems.length), 'Returned by API'],
          ['Data source', 'Backend API', 'RuleWeave'],
          ['Connection', liveLoading ? 'Loading' : liveError ? 'Error' : 'Responding', 'Latest request']
        ]
      : [
          ['Data source', 'Preview', 'Not connected'],
          ['Live records', '—', 'Not available'],
          ['Status', 'Preview', 'Not connected']
        ];

  const isLoading = (isExplorer && loading) || (isLiveSection && liveLoading);
  const currentError = isExplorer ? apiError : liveError;
  const hasError = Boolean(currentError);

  return (
    <div className="workspace-page">
      <div className="workspace-heading">
        <div>
          <div className="eyebrow">
            <span className="eyebrow-dot" />
            {c.eyebrow}
          </div>
          <h1>{c.title}</h1>
          <p className="page-subtitle">{c.desc}</p>
        </div>

        <button className="primary-btn" onClick={() => setShowModal(true)}>
          <Plus size={16} />
          {c.action}
        </button>
      </div>

      <div className="module-stats">
        {displayStats.map(([label, value, description]) => (
          <div className="module-stat" key={label}>
            <span>{label}</span>
            <b>{isLoading ? '...' : value}</b>
            <small>{description}</small>
          </div>
        ))}
      </div>

      {path === 'agents' && (
        <div className="agent-flow panel">
          <div className="panel-heading">
            <div>
              <div className="section-kicker">WORKFLOW OVERVIEW</div>
              <h3>Policy intelligence pipeline</h3>
              <p>Workflow stages shown as a preview.</p>
            </div>
            <span className="live-pill"><i /> PREVIEW</span>
          </div>
          <div className="flow-nodes">
            {[
              ['01', 'Monitor'], ['02', 'Extract'], ['03', 'Compare'],
              ['04', 'Analyse'], ['05', 'Verify'], ['06', 'Personalise']
            ].map(([number, name]) => (
              <div className="flow-node" key={number}>
                <span>{number}</span>
                <b>{name}</b>
              </div>
            ))}
          </div>
        </div>
      )}

      {path === 'sources' && (
        <div className="source-summary">
          <div>
            <Globe2 />
            <b>Official-first source policy</b>
            <span>Only configured trusted sources are eligible for ingestion.</span>
          </div>
          <div>
            <ShieldCheck />
            <b>Source verification</b>
            <span>Source records are retrieved from the backend registry.</span>
          </div>
        </div>
      )}

      {path === 'knowledge' && (
        <div className="query-builder panel">
          <div className="query-icon"><Sparkles size={18} /></div>
          <div className="query-body">
            <b>Policy knowledge base</b>
            <p>RAG question answering is not connected on this page yet.</p>
          </div>
        </div>
      )}

      <div className="panel list-panel">
        <div className="panel-heading list-panel-heading">
          <div>
            <div className="section-kicker">{c.intro.toUpperCase()}</div>
            <h3>{c.intro}</h3>
            <p>
              {isExplorer
                ? 'Policies retrieved from your RuleWeave database.'
                : isLiveSection
                  ? 'Records retrieved from the connected backend API.'
                  : 'This section currently contains preview interface content.'}
            </p>
          </div>

          <button
            className="outline-btn"
            onClick={() => {
              if (isExplorer) loadExplorer();
              else if (isLiveSection) loadLiveData();
              else announce('This preview section is not connected to an export API.');
            }}
          >
            <RefreshCw size={14} /> Refresh
          </button>
        </div>

        <div className="module-tabs">
          {c.tabs.map((item) => (
            <button
              key={item}
              className={tab === item ? 'selected' : ''}
              onClick={() => setTab(item)}
            >
              {item}
            </button>
          ))}
        </div>

        <div className="list-toolbar">
          <div className="list-search">
            <Search size={15} />
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search this workspace..."
            />
          </div>

          <button
            className="filter-btn"
            onClick={() => announce('Use the search box to narrow these records.')}
          >
            <Filter size={14} /> Filters
          </button>

          <button
            className="filter-btn"
            onClick={() => announce('Records are currently displayed in API response order.')}
          >
            <ArrowDownUp size={14} /> Sort
          </button>
        </div>

        <div className="record-list">
          {isLoading && (
            <div className="empty-state">
              <RefreshCw size={25} />
              <b>Loading records...</b>
              <p>Fetching information from the RuleWeave backend.</p>
            </div>
          )}

          {hasError && !isLoading && (
            <div className="empty-state">
              <AlertCircle size={25} />
              <b>Unable to load records</b>
              <p>{String(currentError)}</p>
              <button onClick={() => isExplorer ? loadExplorer() : loadLiveData()}>
                Retry
              </button>
            </div>
          )}

          {!isLoading && !hasError && filtered.map((item, index) => (
            <div className="record-row" key={item.id || `${item.name}-${index}`}>
              <div className="record-leading">
                <div className={'record-symbol symbol-' + (index % 4)}>
                  {path === 'agents' ? (
                    <Bot size={18} />
                  ) : path === 'sources' || path === 'monitoring' ? (
                    <Globe2 size={18} />
                  ) : path === 'reports' ? (
                    <FileText size={18} />
                  ) : (
                    <Layers3 size={18} />
                  )}
                </div>

                <div className="record-main">
                  <div className="record-tags">
                    <span className="tag violet">{item.tag}</span>
                    <span
                      className={
                        'record-status ' +
                        (
                          ['healthy', 'verified', 'running', 'ready', 'read', 'completed']
                            .some((word) => item.status.toLowerCase().includes(word))
                            ? 'success'
                            : ['review', 'degraded', 'retry', 'failed', 'error']
                              .some((word) => item.status.toLowerCase().includes(word))
                              ? 'warning'
                              : 'neutral'
                        )
                      }
                    >
                      {item.status}
                    </span>
                  </div>

                  <b>{item.name}</b>
                  <small>{item.meta}</small>
                  <p>{item.detail}</p>
                </div>
              </div>

              <div className="record-actions">
                {path === 'notifications' &&
                  item.status.toLowerCase().includes('unread') && (
                    <button
                      className="record-open"
                      onClick={() => markAsRead(item)}
                    >
                      Mark read <Check size={14} />
                    </button>
                  )}

                {path === 'saved' && (
                  <button
                    className="record-open"
                    onClick={() => removeSavedPolicy(item)}
                  >
                    Remove <X size={14} />
                  </button>
                )}

                {path !== 'notifications' && path !== 'saved' && (
                  <button
                    className="record-open"
                    onClick={() => announce('Detailed record view is not connected yet.')}
                  >
                    View details <ArrowUpRight size={14} />
                  </button>
                )}
              </div>
            </div>
          ))}

          {!isLoading && !hasError && filtered.length === 0 && (
            <div className="empty-state">
              <FileSearch size={25} />
              <b>
                {isExplorer && policies.length === 0
                  ? 'No policies in your database yet'
                  : isLiveSection
                    ? 'No live records available'
                    : 'No matching records'}
              </b>
              <p>
                {isExplorer && policies.length === 0
                  ? 'Ingest a policy document to make it appear here.'
                  : isLiveSection
                    ? 'The API returned no records for this section.'
                    : 'Try a different keyword or clear your search.'}
              </p>
              {query && (
                <button onClick={() => setQuery('')}>Clear search</button>
              )}
            </div>
          )}
        </div>

        <div className="list-pagination">
          <span>
            {isExplorer
              ? `Showing ${filtered.length} of ${policies.length} database policies`
              : isLiveSection
                ? `Showing ${filtered.length} of ${liveItems.length} live records`
                : `Showing ${filtered.length} preview records`}
          </span>
          <div>
            <button disabled>Previous</button>
            <button className="page-current">1</button>
            <button disabled>Next</button>
          </div>
        </div>
      </div>

      <div className="module-footnote">
        <CircleHelp size={14} />
        <span>
          {isExplorer
            ? 'Explorer records are fetched from the live RuleWeave database.'
            : isLiveSection
              ? 'Records are fetched from the connected RuleWeave API. This does not imply automated monitoring is running.'
              : 'Preview section: this page is not connected to a live backend workflow yet.'}
        </span>
      </div>

      {showModal && (
        <div className="modal-backdrop" onClick={() => setShowModal(false)}>
          <div className="action-modal" onClick={(event) => event.stopPropagation()}>
            <button className="modal-close" onClick={() => setShowModal(false)}>
              <X size={17} />
            </button>

            <div className="modal-icon"><Sparkles size={20} /></div>
            <h3>{c.action}</h3>

            {path === 'reports' ? (
              <>
                <p>Create a report record in the RuleWeave backend.</p>
                <label>
                  REPORT TITLE
                  <input
                    value={modalName}
                    onChange={(event) => setModalName(event.target.value)}
                    placeholder="Enter report title..."
                  />
                </label>
                <div className="modal-actions">
                  <button className="outline-btn" onClick={() => setShowModal(false)}>
                    Cancel
                  </button>
                  <button className="primary-btn" onClick={createReport}>
                    <Check size={15} /> Create report
                  </button>
                </div>
              </>
            ) : (
              <>
                <p>
                  This action is not connected to a backend workflow yet.
                  No data will be saved by this preview.
                </p>
                <div className="modal-actions">
                  <button className="outline-btn" onClick={() => setShowModal(false)}>
                    Close
                  </button>
                </div>
              </>
            )}
          </div>
        </div>
      )}

      {toast && (
        <div className="toast">
          <CheckCircle2 size={16} /> {toast}
        </div>
      )}
    </div>
  );
}
