
import { useEffect, useMemo, useState } from 'react';
import {
  ArrowUpRight, CheckCircle2, CircleAlert, FileDiff,
  Search, ShieldCheck, Sparkles
} from 'lucide-react';
import { api } from '../lib/api';

type ChangeRecord = {
  id: string;
  policy_id: string;
  change_type: string;
  change_category: string;
  significance: string;
  section_reference?: string;
  old_text?: string;
  new_text?: string;
  summary?: string;
  verification_status?: string;
  created_at?: string;
};

type ImpactRecord = {
  id: string;
  change_id: string;
  previous_condition?: string;
  updated_condition?: string;
  difference_explanation?: string;
  why_it_matters?: string;
  affected_groups?: string[];
  uncertainties?: string[];
  recommended_steps?: string[];
  disclaimer?: string;
};

type PolicyRecord = {
  id: string;
  title?: string;
  department?: string;
  issuing_authority?: string;
  category?: string;
};

function normalize<T>(response: any): T[] {
  const data = response?.data ?? response;
  if (Array.isArray(data)) return data;
  if (Array.isArray(data?.value)) return data.value;
  if (Array.isArray(data?.items)) return data.items;
  if (Array.isArray(data?.results)) return data.results;
  return [];
}

export function ChangeIntelligencePage() {
  const [changes, setChanges] = useState<ChangeRecord[]>([]);
  const [impacts, setImpacts] = useState<ImpactRecord[]>([]);
  const [policies, setPolicies] = useState<PolicyRecord[]>([]);
  const [selected, setSelected] = useState('');
  const [mode, setMode] = useState<'side' | 'inline'>('side');
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;

    async function loadData() {
      try {
        setLoading(true);
        setError('');

        const [changeRes, impactRes, policyRes] = await Promise.all([
          api.get('/changes'),
          api.get('/impact'),
          api.get('/policies')
        ]);

        if (!active) return;

        const changeData = normalize<ChangeRecord>(changeRes);
        setChanges(changeData);
        setImpacts(normalize<ImpactRecord>(impactRes));
        setPolicies(normalize<PolicyRecord>(policyRes));

        setSelected(changeData[0]?.id ?? '');
      } catch (err: any) {
        if (active) {
          setError(
            err?.response?.data?.detail ||
            err?.message ||
            'Unable to load change records.'
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    loadData();
    return () => { active = false; };
  }, []);

  const filtered = useMemo(() => {
    return changes.filter(change => {
      const policy = policies.find(p => p.id === change.policy_id);
      const title = policy?.title || change.summary || '';
      return title.toLowerCase().includes(query.toLowerCase()) ||
        (change.summary || '').toLowerCase().includes(query.toLowerCase());
    });
  }, [changes, policies, query]);

  const current = filtered.find(c => c.id === selected) || filtered[0] || null;
  const policy = current
    ? policies.find(p => p.id === current.policy_id)
    : undefined;

  const impact = current
    ? impacts.find(i => i.change_id === current.id)
    : undefined;

  const title = policy?.title || current?.summary || 'Policy change';
  const department = policy?.department ||
    policy?.issuing_authority || 'Department not available';

  const oldText = current?.old_text || impact?.previous_condition ||
    'Previous text unavailable.';

  const newText = current?.new_text || impact?.updated_condition ||
    'Updated text unavailable.';

  const demoRecord = oldText.includes('DEMO SUMMARY') ||
    newText.includes('DEMO SUMMARY');

  if (loading) {
    return <div className="change-page"><h1>Change intelligence</h1><p>Loading changes from RuleWeave...</p></div>;
  }

  if (error) {
    return <div className="change-page"><h1>Change intelligence</h1><p>{error}</p><button className="primary-btn" onClick={() => window.location.reload()}>Retry</button></div>;
  }

  return (
    <div className="change-page">
      <div className="workspace-heading">
        <div>
          <div className="eyebrow"><span className="eyebrow-dot"/> POLICY CHANGE TRACKER</div>
          <h1>Change intelligence</h1>
          <p className="page-subtitle">Explore detected changes, compare versions and review their potential impact.</p>
        </div>
      </div>

      <div className="module-stats">
        <div className="module-stat">
          <span>Changes detected</span>
          <b>{changes.length}</b>
          <small>Records from backend</small>
        </div>
        <div className="module-stat">
          <span>High significance</span>
          <b>{changes.filter(c => c.significance?.toLowerCase() === 'high').length}</b>
          <small>Require priority review</small>
        </div>
        <div className="module-stat">
          <span>Impact assessments</span>
          <b>{impacts.length}</b>
          <small>Available assessments</small>
        </div>
        <div className="module-stat">
          <span>Policies involved</span>
          <b>{new Set(changes.map(c => c.policy_id)).size}</b>
          <small>Unique policies</small>
        </div>
      </div>

      {demoRecord && (
        <div className="module-footnote">
          <CircleAlert size={14}/>
          <span>Demo record: this manually supplied test text is not official legal text.</span>
        </div>
      )}

      {changes.length === 0 ? (
        <section className="panel" style={{ padding: 24 }}>
          <h3>No detected changes yet</h3>
          <p>When the monitoring pipeline detects a policy change, it will appear here.</p>
        </section>
      ) : (
        <div className="change-layout">
          <section className="panel change-list-panel">
            <div className="panel-heading">
              <div>
                <div className="section-kicker">BACKEND RECORDS</div>
                <h3>Detected changes</h3>
              </div>
            </div>

            <div className="change-search">
              <Search size={14}/>
              <input
                value={query}
                onChange={e => setQuery(e.target.value)}
                placeholder="Search changes..."
              />
            </div>

            <div className="change-records">
              {filtered.map(change => {
                const p = policies.find(x => x.id === change.policy_id);
                const name = p?.title || change.summary || 'Policy change';
                const priority = change.significance || 'Unknown';

                return (
                  <button
                    className={'change-record ' + (current?.id === change.id ? 'active' : '')}
                    key={change.id}
                    onClick={() => setSelected(change.id)}
                  >
                    <div className="change-record-top">
                      <span className={'severity ' + (priority.toLowerCase() === 'high' ? 'high' : 'medium')}>
                        {priority} significance
                      </span>
                      <span>{change.change_type}</span>
                    </div>
                    <b>{name}</b>
                    <small>{p?.department || p?.issuing_authority || 'Department unavailable'}</small>
                    <div className="change-record-bottom">
                      <span><FileDiff size={12}/> {change.change_category}</span>
                      <ArrowUpRight size={14}/>
                    </div>
                  </button>
                );
              })}
              {filtered.length === 0 && <p>No matching changes found.</p>}
            </div>

            <div className="list-pagination">
              <span>{filtered.length} backend records</span>
              <span>{filtered.length ? '1 / ' + filtered.length : '0'}</span>
            </div>
          </section>

          {current && (
            <section className="panel diff-panel">
              <div className="diff-heading">
                <div>
                  <div className="section-kicker">CHANGE DETAIL</div>
                  <h3>{title}</h3>
                  <p>{department}</p>
                </div>
                <span className="verified-chip">
                  <CheckCircle2 size={13}/>
                  {current.verification_status || 'Status unavailable'}
                </span>
              </div>

              <div className="diff-meta">
                <span className="meta-chip"><FileDiff size={13}/>{current.change_type}</span>
                <span className="meta-chip"><CircleAlert size={13}/>{current.significance} significance</span>
                <span className="meta-chip"><ShieldCheck size={13}/>{current.change_category}</span>
              </div>

              <div className="diff-controls">
                <div>
                  <span>COMPARISON VIEW</span>
                  <div className="segmented">
                    <button className={mode === 'side' ? 'on' : ''} onClick={() => setMode('side')}>Side by side</button>
                    <button className={mode === 'inline' ? 'on' : ''} onClick={() => setMode('inline')}>Inline diff</button>
                  </div>
                </div>
              </div>

              {mode === 'side' ? (
                <div className="diff-columns">
                  <div className="diff-box old">
                    <div><span className="diff-indicator removed"/> PREVIOUS VERSION</div>
                    <p>{oldText}</p>
                  </div>
                  <div className="diff-box new">
                    <div><span className="diff-indicator added"/> CURRENT VERSION</div>
                    <p>{newText}</p>
                  </div>
                </div>
              ) : (
                <div className="inline-diff">
                  <div className="inline-old">− {oldText}</div>
                  <div className="inline-new">+ {newText}</div>
                </div>
              )}

              <div className="ai-summary">
                <div className="ai-summary-icon"><Sparkles size={16}/></div>
                <div>
                  <b>Change summary</b>
                  <p>{impact?.difference_explanation || current.summary || 'No summary available.'}</p>
                </div>
              </div>

              {impact && (
                <>
                  <div className="ai-summary">
                    <div className="ai-summary-icon"><ShieldCheck size={16}/></div>
                    <div>
                      <b>Why it matters</b>
                      <p>{impact.why_it_matters || 'No impact explanation available.'}</p>
                    </div>
                  </div>

                  <div className="evidence-row">
                    <div>
                      <span>AFFECTED GROUPS</span>
                      <b>{impact.affected_groups?.join(', ') || 'Not specified'}</b>
                    </div>
                  </div>

                  <div className="evidence-row">
                    <div>
                      <span>RECOMMENDED REVIEW STEPS</span>
                      <ul>
                        {impact.recommended_steps?.map((step, index) => (
                          <li key={index}>{step}</li>
                        ))}
                      </ul>
                    </div>
                  </div>

                  {impact.uncertainties?.length ? (
                    <div className="evidence-row">
                      <div>
                        <span>UNCERTAINTIES</span>
                        <ul>{impact.uncertainties.map((item, index) => <li key={index}>{item}</li>)}</ul>
                      </div>
                    </div>
                  ) : null}

                  <p className="module-footnote">{impact.disclaimer || 'Informational analysis only. Review the original source before taking action.'}</p>
                </>
              )}

              <div className="evidence-row">
                <div>
                  <span>SOURCE SECTION</span>
                  <b>{current.section_reference || 'Not specified'}</b>
                </div>
                <div>
                  <span>RECORD STATUS</span>
                  <b>{current.verification_status || 'Not available'}</b>
                </div>
              </div>
            </section>
          )}
        </div>
      )}
    </div>
  );
}
