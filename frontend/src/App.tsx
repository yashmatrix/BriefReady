import { useMemo, useRef, useState } from 'react';
import {
  AlertCircle,
  ArrowDownToLine,
  ArrowRight,
  Check,
  CheckCircle2,
  CircleHelp,
  Copy,
  FileText,
  ListChecks,
  LoaderCircle,
  MessageCircle,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  Trash2,
} from 'lucide-react';
import { analyzeRequest, applyReply } from './lib/api';
import FeatureCard from './components/FeatureCard';
import StatusBadge from './components/StatusBadge';
import type {
  AnalyzeResponse,
  ClientQuestion,
  ClarityScore,
  EvidenceItem,
  ProjectType,
  ReplyResponse,
  Status,
} from './types';

const EXAMPLES = [
  { label: 'Vague request', value: 'Build a modern website quickly.' },
  {
    label: 'Online store',
    value: 'Build an online store. I do not want a payment gateway. We can launch on 15 December, or maybe end of January if the content is late.',
  },
  {
    label: 'Mobile app',
    value: 'Need a mobile app for my gym: simple and clean, with login, bookings, payments, chat and a dashboard, ASAP. Budget ₹50,000. Maybe a newsletter if there is time. Make it 3 screens only. 5 screens would be better.',
  },
  {
    label: 'Hinglish',
    value: 'Mujhe ek online store banana hai, jaldi chahiye. Payment gateway nahi chahiye. Budget kam hai, sasta karo.',
  },
];

function recomputeScore(items: EvidenceItem[]): ClarityScore {
  const total = items.length;
  const confirmed = items.filter((item) => item.status === 'Confirmed').length;
  const undecided = total - confirmed;
  const ratio = total ? undecided / total : 0;
  return {
    confirmed,
    total,
    vague_terms: items.filter((item) => item.kind === 'vague' && item.status !== 'Confirmed').length,
    conflicts: new Set(items.filter((item) => item.group_id).map((item) => item.group_id)).size,
    flagged: items.filter((item) => item.flags.length > 0).length,
    undecided,
    risk: ratio > 0.6 ? 'High' : ratio > 0.3 ? 'Medium' : 'Low',
  };
}

function briefFromItems(items: EvidenceItem[]) {
  const confirmed = items.filter((item) => item.status === 'Confirmed');
  const unresolved = items.filter((item) => item.status !== 'Confirmed');
  const section = (predicate: (item: EvidenceItem) => boolean) => {
    const values = confirmed.filter(predicate).map((item) => {
      const quoted = item.quote ? ` _(${item.source === 'Client reply' ? 'client reply' : 'client'}: “${item.quote}”)_` : '';
      const evidence = quoted + (item.team_note ? ` (our note: ${item.team_note})` : '');
      return `- ${item.label}${evidence}`;
    });
    return values.length ? values.join('\n') : '- To be confirmed';
  };
  return [
    '# Project brief (draft)',
    '_Built from confirmed facts only. Unresolved points are listed under To be confirmed._',
    '',
    '## Deliverables',
    section((item) => item.kind === 'deliverable' && item.polarity === 'required'),
    '',
    '## In scope',
    section((item) => item.kind === 'feature' && item.polarity === 'required'),
    '',
    '## Out of scope',
    section((item) => item.polarity === 'excluded'),
    '',
    '## Dates, numbers and decisions',
    section((item) => item.kind === 'number' || item.kind === 'decision'),
    '',
    '## To be confirmed',
    unresolved.length ? unresolved.map((item) => `- ${item.label}: ${item.status}`).join('\n') : '- Nothing outstanding',
  ].join('\n');
}

function checklistFromItems(items: EvidenceItem[]) {
  return [
    '# Deliverables checklist',
    ...items.map((item) => `${item.status === 'Confirmed' ? '- [x]' : '- [ ]'} ${item.label}${item.polarity === 'excluded' ? ' (excluded)' : item.status !== 'Confirmed' ? ' (to be confirmed)' : ''}`),
  ].join('\n');
}

function questionsMarkdown(questions: ClientQuestion[]) {
  if (!questions.length) return '# Questions for the client\nNo open questions.';
  const priorities = ['', 'Low', 'Medium', 'High'];
  return [
    '# Questions for the client',
    ...questions.map((question, index) => `${index + 1}. [${priorities[question.priority]}] ${question.text}\n   - Why it matters: ${question.why}\n   - Suggested default (a suggestion, not a fact): ${question.suggested_default}`),
  ].join('\n');
}

async function copyText(value: string) {
  try {
    await navigator.clipboard.writeText(value);
  } catch {
    const field = document.createElement('textarea');
    field.value = value;
    field.style.position = 'fixed';
    field.style.opacity = '0';
    document.body.appendChild(field);
    field.select();
    document.execCommand('copy');
    field.remove();
  }
}

function downloadFile(filename: string, data: string, mime = 'text/markdown;charset=utf-8') {
  const blob = new Blob([data], { type: mime });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

function escapeHtml(value: string) {
  return value.replace(/[&<>"']/g, (character) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  })[character] || character);
}

function makeClientPage(questions: ClientQuestion[]) {
  const cards = questions.map((question, index) => `
    <section class="question">
      <strong>${index + 1}. ${escapeHtml(question.text)}</strong>
      <p>${escapeHtml(question.why)}</p>
      <textarea rows="3" aria-label="Answer ${index + 1}" id="answer-${index}"></textarea>
      <button type="button" onclick="document.getElementById('answer-${index}').value=${escapeHtml(JSON.stringify(question.suggested_default))}">Use suggestion: ${escapeHtml(question.suggested_default)}</button>
    </section>`).join('');
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Questions about your project</title><style>
    body{font:16px/1.55 Inter,system-ui,sans-serif;background:#17181b;color:#d8d6d1;max-width:720px;margin:0 auto;padding:28px;color-scheme:dark}
    h1{letter-spacing:-1px;line-height:1.1}.question{background:#202226;border:1px solid #34363b;border-radius:12px;padding:20px;margin:16px 0}
    p{color:#aaa7a1}textarea{box-sizing:border-box;width:100%;font:inherit;border:1px solid #34363b;border-radius:4px;padding:8px;margin:10px 0;background:#1b1d21;color:#f4f3ef}
    button{font:500 14px Inter,system-ui;border:1px solid #34363b;border-radius:8px;padding:9px 14px;background:#26282d;color:#f4f3ef;cursor:pointer}
    .primary{background:#3292ed;color:#fff;border:0;border-radius:9999px;padding:12px 20px}.note{color:#85827d;font-size:13px}
  </style></head><body><h1>A few quick questions</h1><p>Please answer in your own words. Suggested answers are only suggestions: use them or replace them.</p>${cards}
  <button class="primary" type="button" onclick="copyAnswers()">Copy my answers</button> <span class="note" id="message" aria-live="polite"></span>
  <script>function copyAnswers(){const values=[${questions.map((_, index) => `document.getElementById('answer-${index}').value.trim()`).join(',')}].filter(Boolean);const text=values.join('. ');if(navigator.clipboard){navigator.clipboard.writeText(text).then(()=>document.getElementById('message').textContent='Copied. Send this to your freelancer.')}else{window.prompt('Copy your answers',text)}}</script></body></html>`;
}

function App() {
  const [requestText, setRequestText] = useState('');
  const [projectType, setProjectType] = useState<ProjectType>('auto');
  const [result, setResult] = useState<AnalyzeResponse | null>(null);
  const [activeTab, setActiveTab] = useState<'brief' | 'list' | 'qs'>('brief');
  const [briefDraft, setBriefDraft] = useState('');
  const [checklistDraft, setChecklistDraft] = useState('');
  const [briefEdited, setBriefEdited] = useState(false);
  const [checklistEdited, setChecklistEdited] = useState(false);
  const [replyText, setReplyText] = useState('');
  const [replyResult, setReplyResult] = useState<ReplyResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [replyLoading, setReplyLoading] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [noteDrafts, setNoteDrafts] = useState<Record<string, string>>({});
  const [copied, setCopied] = useState(false);
  const replySectionRef = useRef<HTMLDivElement | null>(null);

  const questions = result?.questions ?? [];
  const currentMarkdown = useMemo(() => {
    if (!result) return '';
    if (activeTab === 'brief') return briefDraft;
    if (activeTab === 'list') return checklistDraft;
    return questionsMarkdown(questions);
  }, [activeTab, briefDraft, checklistDraft, questions, result]);

  function replaceItems(items: EvidenceItem[], questionList?: ClientQuestion[]) {
    if (!result) return;
    const next: AnalyzeResponse = {
      ...result,
      items,
      questions: questionList ?? deriveQuestions(items),
      score: recomputeScore(items),
    };
    setResult(next);
    if (!briefEdited) setBriefDraft(briefFromItems(items));
    if (!checklistEdited) setChecklistDraft(checklistFromItems(items));
    setReplyResult(null);
  }

  function deriveQuestions(items: EvidenceItem[]) {
    const byKey = new Map<string, ClientQuestion>();
    items.filter((item) => item.status !== 'Confirmed').forEach((item) => {
      item.questions.forEach((question) => {
        if (!byKey.has(question.key)) byKey.set(question.key, question);
      });
    });
    return [...byKey.values()].sort((a, b) => b.priority - a.priority || a.text.localeCompare(b.text));
  }

  async function runAnalysis(text = requestText) {
    if (!text.trim()) {
      setError('Paste a project request before analyzing it.');
      return;
    }
    setLoading(true);
    setError('');
    setNotice('');
    setReplyResult(null);
    setNoteDrafts({});
    setReplyText('');
    try {
      const response = await analyzeRequest(text.trim(), projectType);
      setResult(response);
      setActiveTab('brief');
      setBriefDraft(briefFromItems(response.items));
      setChecklistDraft(checklistFromItems(response.items));
      setBriefEdited(false);
      setChecklistEdited(false);
      setRequestText(text.trim());
      setTimeout(() => document.getElementById('review')?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 50);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not analyze this request.');
    } finally {
      setLoading(false);
    }
  }

  function updateItem(itemId: string, updater: (item: EvidenceItem) => EvidenceItem) {
    if (!result) return;
    const nextItems = result.items.map((item) => item.id === itemId ? updater({ ...item }) : item);
    replaceItems(nextItems);
  }

  function setItemStatus(item: EvidenceItem, nextStatus: Status) {
    if (nextStatus === 'Confirmed') {
      const locked = item.flags.length > 0 || item.kind === 'missing' || item.kind === 'vague' || !item.quote;
      if (locked) {
        setNotice('This item cannot be auto-confirmed. Accept a suggested reading where available, or add a note recording the client’s confirmation.');
        return;
      }
    }
    updateItem(item.id, (current) => ({
      ...current,
      status: nextStatus,
      edited: true,
      reason: nextStatus === 'Confirmed' ? 'Manually marked Confirmed after review; quote is present.' : current.reason,
    }));
    setNotice('Item updated. The generated brief uses Confirmed items only.');
  }

  function acceptSuggestedReading(item: EvidenceItem) {
    updateItem(item.id, (current) => ({
      ...current,
      status: 'Confirmed',
      polarity: current.suggested_reading || current.polarity,
      flags: [],
      questions: [],
      reason: `You accepted the suggested reading: ${current.suggested_reading || 'required'}.`,
      edited: true,
      group_id: null,
      suggested_reading: null,
    }));
    setNotice('Suggested interpretation accepted. This user decision is now reflected in the draft.');
  }

  function useConflictValue(item: EvidenceItem) {
    if (!result || !item.group_id) return;
    const chosen = result.items.find((candidate) => candidate.id === item.id);
    const nextItems = result.items
      .filter((candidate) => candidate.group_id !== item.group_id || candidate.id === item.id)
      .map((candidate) => candidate.id === item.id ? {
        ...candidate,
        status: 'Confirmed' as Status,
        flags: [],
        questions: [],
        group_id: null,
        reason: 'You selected this value and removed the conflicting alternatives.',
        edited: true,
      } : candidate);
    replaceItems(nextItems);
    setNotice(`Selected “${chosen?.quote || chosen?.label}” and removed the competing value(s).`);
  }

  function confirmWithNote(item: EvidenceItem) {
    const note = (noteDrafts[item.id] || '').trim();
    if (!note) {
      setNotice('Add a short note explaining how the client confirmed this item.');
      return;
    }
    if (!result) return;
    const baseItems = item.group_id
      ? result.items.filter((candidate) => candidate.group_id !== item.group_id || candidate.id === item.id)
      : result.items;
    const nextItems = baseItems.map((candidate) => candidate.id === item.id ? {
      ...candidate,
      kind: candidate.kind === 'missing' || candidate.kind === 'vague' ? 'decision' as const : candidate.kind,
      status: 'Confirmed' as Status,
      polarity: candidate.polarity === 'undecided' ? 'required' as const : candidate.polarity,
      flags: [],
      questions: [],
      source: candidate.quote ? candidate.source : 'Client confirmation note',
      label: candidate.label.replace(/^Vague: /, 'Clarified: '),
      reason: 'A human reviewer recorded that the client confirmed this point.',
      team_note: note,
      edited: true,
      group_id: null,
    } : candidate);
    replaceItems(nextItems);
    setNoteDrafts((current) => ({ ...current, [item.id]: '' }));
    setNotice('Client confirmation note recorded. The brief now includes this item.');
  }

  function editQuestion(key: string, text: string) {
    if (!result) return;
    const items = result.items.map((item) => ({
      ...item,
      questions: item.questions.map((question) => question.key === key ? { ...question, text } : question),
    }));
    const updatedQuestions = result.questions.map((question) => question.key === key ? { ...question, text } : question);
    setResult({ ...result, items, questions: updatedQuestions });
  }

  async function copyCurrent() {
    if (!currentMarkdown) return;
    await copyText(currentMarkdown);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1200);
  }

  async function applyClientReply() {
    if (!result || !replyText.trim()) {
      setNotice('Paste the client’s reply before applying it.');
      return;
    }
    setReplyLoading(true);
    setNotice('');
    try {
      const response = await applyReply(result.original_text, result.project_type, result.items, replyText.trim());
      setResult((current) => current ? {
        ...current,
        items: response.items,
        questions: response.questions,
        score: response.after_score,
      } : current);
      if (!briefEdited) setBriefDraft(briefFromItems(response.items));
      if (!checklistEdited) setChecklistDraft(checklistFromItems(response.items));
      setReplyResult(response);
      setNotice(response.message);
    } catch (caught) {
      setNotice(caught instanceof Error ? caught.message : 'Could not apply the client reply.');
    } finally {
      setReplyLoading(false);
    }
  }

  function clearAll() {
    setRequestText('');
    setReplyText('');
    setResult(null);
    setReplyResult(null);
    setBriefDraft('');
    setChecklistDraft('');
    setBriefEdited(false);
    setChecklistEdited(false);
    setNoteDrafts({});
    setError('');
    setNotice('');
    setActiveTab('brief');
  }

  function insertExample(value: string) {
    setRequestText(value);
    void runAnalysis(value);
  }

  function copyQuestion(question: ClientQuestion) {
    void copyText(question.text);
    setNotice('Question copied.');
  }

  function downloadCurrent() {
    if (!result || !currentMarkdown) return;
    downloadFile(`briefready-${activeTab}.md`, currentMarkdown);
  }

  function downloadClientPage() {
    if (!questions.length) return;
    downloadFile('briefready-client-questions.html', makeClientPage(questions), 'text/html;charset=utf-8');
  }

  const highlightedSegments = useMemo(() => {
    if (!result) return [];
    // The server counts characters like Python does (an emoji is 1), so split the same way.
    const chars = Array.from(result.original_text);
    const cut = (from: number, to?: number) => chars.slice(from, to).join('');
    const spans = result.items
      .filter((item) => item.quote && item.start != null && item.end != null && item.start >= 0 && item.end <= chars.length)
      .sort((a, b) => (a.start ?? 0) - (b.start ?? 0) || (a.end ?? 0) - (b.end ?? 0));
    const segments: Array<{ text: string; item?: EvidenceItem }> = [];
    let cursor = 0;
    spans.forEach((item) => {
      const start = item.start as number;
      const end = item.end as number;
      if (start < cursor || end <= start) return;
      if (start > cursor) segments.push({ text: cut(cursor, start) });
      segments.push({ text: cut(start, end), item });
      cursor = end;
    });
    if (cursor < chars.length) segments.push({ text: cut(cursor) });
    return segments;
  }, [result]);

  return (
    <div className="app-shell">
      <nav className="top-nav">
        <a className="wordmark" href="#top" aria-label="BriefReady home">BriefReady</a>
        <div className="nav-right">
          <a className="nav-link" href="#how">How it works</a>
          <a className="utility-button" href="#app">Try it</a>
          <span className="prototype-badge">Evidence-first project briefs</span>
        </div>
      </nav>

      <header className="hero-band" id="top">
        <div className="sticker-dots" aria-hidden="true">
          <i className="dot-purple" /><i className="dot-pink" /><i className="dot-orange" />
          <i className="dot-teal" /><i className="dot-green" /><i className="dot-sky" />
        </div>
        <span className="eyebrow hero-eyebrow">BRIEFING, WITHOUT THE GUESSWORK</span>
        <h1>Turn vague project requests into clear, evidence-backed briefs.</h1>
        <p>Evidence before label. Every Confirmed or Unclear point quotes the client; anything uncertain goes to a person, never to auto-confirmation.</p>
        <div className="hero-actions">
          <a className="primary-button" href="#app">Paste a request <ArrowRight size={17} /></a>
          <a className="secondary-button" href="#how">See how it works</a>
        </div>
      </header>

      <main className="main-container">
        <section className="card input-card" id="app">
          <div className="section-heading-row">
            <div>
              <span className="eyebrow">START WITH THE CLIENT’S WORDS</span>
              <h2>Paste one project request</h2>
              <p className="muted">English or mixed Hinglish. Up to 4,000 characters.</p>
            </div>
            <span className="privacy-note"><ShieldCheck size={16} /> No account or database</span>
          </div>
          <label className="sr-only" htmlFor="request-text">Project request</label>
          <textarea
            id="request-text"
            className="request-input"
            maxLength={4000}
            value={requestText}
            onChange={(event) => setRequestText(event.target.value)}
            placeholder="e.g. Build a modern website quickly."
          />
          <div className="input-actions">
            <button className="primary-button" type="button" disabled={loading} onClick={() => void runAnalysis()}>
              {loading ? <LoaderCircle size={17} className="spin" /> : <Sparkles size={17} />}
              {loading ? 'Analyzing…' : 'Analyze request'}
            </button>
            <label className="project-type-label" htmlFor="project-type">Project type
              <select id="project-type" value={projectType} onChange={(event) => setProjectType(event.target.value as ProjectType)}>
                <option value="auto">Auto-detect</option>
                <option value="website">Website</option>
                <option value="app">App</option>
                <option value="design">Design</option>
                <option value="content">Content</option>
              </select>
            </label>
            <span className="input-spacer" />
            <span className="muted try-label">Try:</span>
            {EXAMPLES.map((example) => (
              <button className="example-button" key={example.label} type="button" disabled={loading} onClick={() => insertExample(example.value)}>{example.label}</button>
            ))}
            <button className="clear-button" type="button" onClick={clearAll}><Trash2 size={15} /> Clear all</button>
            <span className="character-count">{requestText.length} / 4000</span>
          </div>
          {error && <div className="alert alert-error" role="alert"><AlertCircle size={17} /> {error}</div>}
          {notice && !result && <div className="alert alert-info" role="status">{notice}</div>}
        </section>

        {result && (
          <section id="review" className="review-section">
            <section className="card score-card" aria-label="Clarity and scope risk">
              <div className="score-heading">
                <div><span className="eyebrow">READINESS SNAPSHOT</span><h2>Clarity and scope risk</h2></div>
                <div className="score-meta">
                  <span className={`risk-pill risk-${result.score.risk.toLowerCase()}`}>{result.score.risk} risk to start</span>
                  <span className="muted project-type-tag">{result.project_type} request</span>
                </div>
              </div>
              <div className="progress-track" role="img" aria-label={`${result.score.confirmed} of ${result.score.total} items clear`}>
                <span style={{ width: `${result.score.total ? (result.score.confirmed / result.score.total) * 100 : 0}%` }} />
              </div>
              <div className="score-grid">
                <div><strong>{result.score.confirmed} of {result.score.total}</strong><span>Clear</span></div>
                <div><strong>{result.score.vague_terms}</strong><span>Vague terms</span></div>
                <div><strong>{result.score.conflicts}</strong><span>Conflicts</span></div>
                <div><strong>{result.score.flagged}</strong><span>Flagged for review</span></div>
                <div><strong>{result.score.undecided}</strong><span>Undecided items</span></div>
              </div>
              <div className="gate-row">
                <span><CheckCircle2 size={15} /> Gate 1: {result.quote_gate}</span>
                <span><ShieldCheck size={15} /> Gate 2: interpretation check</span>
                <span><ListChecks size={15} /> Gate 3: {result.project_type} checklist</span>
              </div>
              {result.notice && <p className="engine-notice">{result.notice}</p>}
            </section>

            <div className="three-pane-grid">
              <section className="card pane-card original-pane">
                <div className="pane-heading">
                  <div><span className="eyebrow">SOURCE</span><h3>Original request</h3></div>
                  <span className="pane-count">{result.original_text.length} chars</span>
                </div>
                <div className="original-copy" aria-label="Original request with evidence highlights">
                  {highlightedSegments.map((segment, index) => segment.item ? (
                    <mark
                      key={`${segment.item.id}-${index}`}
                      className={segment.item.status === 'Confirmed' ? 'highlight-confirmed' : 'highlight-unclear'}
                      title={`${segment.item.label} — ${segment.item.status}`}
                      role="button"
                      tabIndex={0}
                      onClick={() => document.getElementById(`item-${segment.item?.id}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' })}
                      onKeyDown={(event) => {
                        if (event.key === 'Enter' || event.key === ' ') document.getElementById(`item-${segment.item?.id}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' });
                      }}
                    >{segment.text}</mark>
                  ) : <span key={`text-${index}`}>{segment.text}</span>)}
                </div>
                <div className="highlight-legend">
                  <span><i className="legend-confirmed" /> Confirmed</span>
                  <span><i className="legend-unclear" /> Unclear</span>
                </div>
                <p className="pane-footnote">Select a highlighted quote to jump to its item. Solid green underline = Confirmed; dashed amber underline = Unclear.</p>
              </section>

              <section className="card pane-card items-pane">
                <div className="pane-heading">
                  <div><span className="eyebrow">REVIEW EACH POINT</span><h3>Items</h3></div>
                  <span className="pane-count">{result.items.length} items</span>
                </div>
                <div className="item-list">
                  {result.items.length ? result.items.map((item) => (
                    <article className={`item-card ${item.flags.length && item.status !== 'Confirmed' ? 'item-needs-review' : ''}`} id={`item-${item.id}`} key={item.id}>
                      <div className="item-topline">
                        <StatusBadge status={item.status} />
                        {item.flags.length > 0 && item.status !== 'Confirmed' && <span className="review-badge"><AlertCircle size={12} /> Review</span>}
                        {item.polarity === 'excluded' && <span className="neutral-badge">Excluded</span>}
                        {item.edited && <span className="neutral-badge">Edited</span>}
                        <span className="item-top-spacer" />
                        <label className="sr-only" htmlFor={`status-${item.id}`}>Status for {item.label}</label>
                        <select id={`status-${item.id}`} className="status-select" value={item.status} onChange={(event) => setItemStatus(item, event.target.value as Status)}>
                          <option value="Confirmed" disabled={item.flags.length > 0 || item.kind === 'vague' || item.kind === 'missing' || !item.quote}>Confirmed</option>
                          <option value="Unclear">Unclear</option>
                          <option value="Missing" disabled={Boolean(item.quote)}>Missing</option>
                        </select>
                      </div>
                      <label className="sr-only" htmlFor={`label-${item.id}`}>Item description</label>
                      <input
                        id={`label-${item.id}`}
                        className="item-label-input"
                        value={item.label}
                        onChange={(event) => updateItem(item.id, (current) => ({
                          ...current,
                          label: event.target.value,
                          edited: true,
                          // A reworded claim must be reviewed again before it counts as Confirmed.
                          ...(current.status === 'Confirmed' ? {
                            status: 'Unclear' as Status,
                            flags: [{ type: 'fuzzy' as const, message: 'Description edited after confirmation. Add a client confirmation note.' }],
                          } : {}),
                        }))}
                      />
                      <div className="item-evidence">
                        {item.quote ? <><strong>{item.source === 'Request' ? 'Client' : item.source}:</strong> “{item.quote}”</> : item.source === 'Checklist' ? 'No quote. Added by the project-type checklist.' : item.source}
                      </div>
                      <p className="item-reason">{item.reason}</p>
                      {item.team_note && <p className="team-note"><strong>Team note:</strong> {item.team_note}</p>}
                      {item.flags.map((flag, index) => <div className="flag-message" key={`${item.id}-flag-${index}`}><AlertCircle size={14} /> <span>{flag.message}</span></div>)}
                      {item.condition && <p className="condition-line">Condition captured: “{item.condition}”</p>}
                      {item.status !== 'Confirmed' && (
                        <div className="item-actions">
                          {item.suggested_reading && <button className="mini-action primary-mini" type="button" onClick={() => acceptSuggestedReading(item)}>Accept reading: {item.suggested_reading}</button>}
                          {item.group_id && <button className="mini-action" type="button" onClick={() => useConflictValue(item)}>Use this value</button>}
                          <div className="note-confirm-row">
                            <input
                              aria-label={`Client confirmation note for ${item.label}`}
                              placeholder="Note: client confirmed…"
                              value={noteDrafts[item.id] || ''}
                              onChange={(event) => setNoteDrafts((current) => ({ ...current, [item.id]: event.target.value }))}
                            />
                            <button className="mini-action" type="button" onClick={() => confirmWithNote(item)}>Client confirmed</button>
                          </div>
                        </div>
                      )}
                    </article>
                  )) : <p className="empty-note">Nothing detected. Try a little more detail.</p>}
                </div>
              </section>

              <section className="card pane-card output-pane">
                <div className="tabs" role="tablist" aria-label="Generated outputs">
                  <button type="button" role="tab" aria-selected={activeTab === 'brief'} onClick={() => setActiveTab('brief')}><FileText size={15} /> Brief</button>
                  <button type="button" role="tab" aria-selected={activeTab === 'list'} onClick={() => setActiveTab('list')}><ListChecks size={15} /> Checklist</button>
                  <button type="button" role="tab" aria-selected={activeTab === 'qs'} onClick={() => setActiveTab('qs')}><MessageCircle size={15} /> Questions</button>
                </div>
                {((activeTab === 'brief' && briefEdited) || (activeTab === 'list' && checklistEdited)) && (
                  <p className="team-note" role="status">You edited this by hand, so newer item changes are not included. Use “Reset to generated” to include them.</p>
                )}
                <div className="output-actions">
                  <button className="mini-action" type="button" onClick={() => void copyCurrent()}><Copy size={14} /> {copied ? 'Copied ✓' : 'Copy'}</button>
                  {activeTab !== 'qs' && <button className="mini-action" type="button" onClick={downloadCurrent}><ArrowDownToLine size={14} /> Download .md</button>}
                </div>

                {activeTab === 'brief' && (
                  <div className="output-content">
                    <div className="output-intro"><strong>Draft from confirmed facts only</strong><span>Anything unresolved stays under To be confirmed.</span></div>
                    <label className="sr-only" htmlFor="brief-draft">Editable project brief</label>
                    <textarea id="brief-draft" className="markdown-editor" value={briefDraft} onChange={(event) => { setBriefDraft(event.target.value); setBriefEdited(true); }} />
                    {briefEdited && <button className="reset-draft" type="button" onClick={() => { setBriefDraft(briefFromItems(result.items)); setBriefEdited(false); }}><RotateCcw size={13} /> Reset to generated</button>}
                  </div>
                )}

                {activeTab === 'list' && (
                  <div className="output-content">
                    <label className="sr-only" htmlFor="checklist-draft">Editable deliverables checklist</label>
                    <textarea id="checklist-draft" className="markdown-editor" value={checklistDraft} onChange={(event) => { setChecklistDraft(event.target.value); setChecklistEdited(true); }} />
                    {checklistEdited && <button className="reset-draft" type="button" onClick={() => { setChecklistDraft(checklistFromItems(result.items)); setChecklistEdited(false); }}><RotateCcw size={13} /> Reset to generated</button>}
                  </div>
                )}

                {activeTab === 'qs' && (
                  <div className="question-list">
                    {questions.length > 0 ? <>
                      <button className="mini-action client-page-download" type="button" onClick={downloadClientPage}><ArrowDownToLine size={14} /> Download client page (.html)</button>
                      {questions.map((question, index) => (
                        <article className="question-card" key={question.key}>
                          <div className="question-meta">
                            <span className={`priority-pill priority-${question.priority}`}>{['', 'Low', 'Medium', 'High'][question.priority]} priority</span>
                            <span className="question-index">Question {index + 1}</span>
                            <button className="icon-copy" type="button" aria-label="Copy question" onClick={() => copyQuestion(question)}><Copy size={14} /></button>
                          </div>
                          <label className="sr-only" htmlFor={`question-${question.key}`}>Edit question</label>
                          <input id={`question-${question.key}`} className="question-input" value={question.text} onChange={(event) => editQuestion(question.key, event.target.value)} />
                          <p><strong>Why it matters:</strong> {question.why}</p>
                          <p><strong>Suggested default</strong> <span className="not-a-fact">(a suggestion, not a fact)</span>: {question.suggested_default}</p>
                        </article>
                      ))}
                    </> : <div className="no-questions"><CheckCircle2 size={22} /><strong>No open questions</strong><span>Every checklist decision currently has an answer.</span></div>}
                  </div>
                )}
              </section>
            </div>

            {notice && <div className="alert alert-info review-notice" role="status"><CircleHelp size={16} /> {notice}</div>}

            <section className="card answer-card" ref={replySectionRef}>
              <div className="answer-heading">
                <div><span className="eyebrow">CLOSE THE LOOP</span><h2>Answer-back loop</h2><p className="muted">Paste the client’s reply. Answers are matched to open questions, checked again, and added with the reply as the source.</p></div>
                <span className="answer-icon"><MessageCircle size={22} /></span>
              </div>
              <label className="sr-only" htmlFor="client-reply">Client reply</label>
              <textarea id="client-reply" className="reply-input" maxLength={3000} value={replyText} onChange={(event) => setReplyText(event.target.value)} placeholder="Paste the client's response here…" />
              <div className="reply-actions">
                <button className="primary-button" type="button" disabled={replyLoading || !replyText.trim()} onClick={() => void applyClientReply()}>
                  {replyLoading ? <LoaderCircle size={16} className="spin" /> : <Check size={16} />}
                  {replyLoading ? 'Applying…' : 'Apply client reply'}
                </button>
                <button className="secondary-button small-secondary" type="button" onClick={() => setReplyText('Launch on 15 December. Customers will pay by UPI or cash on delivery. About 40 products, 5 pages, I will send the content and photos. Budget ₹40,000, 2 rounds of revisions.')}>Insert sample reply</button>
                <span className="character-count">{replyText.length} / 3000</span>
              </div>

              {replyResult && (
                <div className="before-after">
                  <h3>Before and after</h3>
                  <p className="muted">Clear: {replyResult.before_score.confirmed} of {replyResult.before_score.total} → {replyResult.after_score.confirmed} of {replyResult.after_score.total}. Undecided: {replyResult.before_score.undecided} → {replyResult.after_score.undecided}.</p>
                  <div className="table-scroll"><table>
                    <thead><tr><th>Item (old → new value)</th><th>Before</th><th>After</th></tr></thead>
                    <tbody>{replyResult.changes.length ? replyResult.changes.map((change) => <tr key={`${change.item_id}-${change.label}`}><td>{change.label}<br /><small>{change.previous_value ?? '—'} → {change.new_value ?? '—'}</small></td><td>{change.before}</td><td>{change.after}</td></tr>) : <tr><td colSpan={3}>No open question matched this reply.</td></tr>}</tbody>
                  </table></div>
                </div>
              )}
            </section>
          </section>
        )}

        <section id="how" className="how-section">
          <div className="feature-grid">
            <FeatureCard color="purple" icon={<ShieldCheck size={21} />} title="Evidence-gated">Every Confirmed or Unclear point quotes the request. The server checks that the quote exists.</FeatureCard>
            <FeatureCard color="pink" icon={<AlertCircle size={21} />} title="Interpretation-checked">Negation, conditions, contradictions and conflicting dates or numbers go to human review.</FeatureCard>
            <FeatureCard color="teal" icon={<CheckCircle2 size={21} />} title="Human in control">Every label is editable. Nothing becomes Confirmed without a verified quote or an explicit client-confirmation note.</FeatureCard>
          </div>
          <section className="card label-guide">
            <span className="eyebrow">THE REVIEW RULES</span>
            <h2>How every point is labelled</h2>
            <div className="label-guide-grid">
              <div><StatusBadge status="Confirmed" /><p>Stated clearly in the request. Quote shown. No review flag.</p></div>
              <div><StatusBadge status="Unclear" /><p>Stated, but vague, conditional, negated or in conflict. Quote shown. Review badge where interpretation is uncertain.</p></div>
              <div><StatusBadge status="Missing" /><p>An important decision the request does not settle. No quote. Becomes a client question.</p></div>
            </div>
            <div className="confirmation-rule"><strong>Confirmation rule.</strong> An item can reach Confirmed automatically only if its quote is verified, it carries no review flag, and its polarity and condition are unambiguous. Anything else goes to a person, never to automatic confirmation.</div>
            <p className="muted known-limits">Known limits: cue-word rules cannot understand every sentence, so the tool errs towards flagging. A false flag costs one click; a false Confirmed can cost a client dispute.</p>
          </section>
        </section>
      </main>

      <footer className="site-footer">
        <div className="footer-grid">
          <div><h3>Responsible design</h3><p>No accounts or database. Requests are processed by your backend and are not saved by this app. If an LLM key is configured, request text is also sent to that configured model provider.</p></div>
          <div><h3>Human oversight</h3><p>AI output may be wrong. The tool drafts; you decide. Suggested defaults are suggestions, never facts.</p></div>
          <div><h3>Out of scope</h3><p>Prices, contracts, project management, logins and payments. BriefReady solves the moment before work begins.</p></div>
        </div>
        <div className="footer-bottom"><span>BriefReady</span><span>Evidence before label. Never an assumption presented as fact.</span></div>
      </footer>
    </div>
  );
}

export default App