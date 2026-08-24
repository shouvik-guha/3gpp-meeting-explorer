import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import axios from 'axios';
import { AgGridReact } from 'ag-grid-react';
import { AllCommunityModule, ModuleRegistry } from 'ag-grid-community';
import 'ag-grid-community/styles/ag-grid.css';
import 'ag-grid-community/styles/ag-theme-quartz.css';
import './style.css';

ModuleRegistry.registerModules([AllCommunityModule]);

const api = axios.create({ baseURL: 'http://localhost:8000/api' });

type TreeNode = { id: string; label: string; has_children: boolean };
type TDoc = { id: string; title?: string; source_company?: string; agenda?: string; doc_type?: string; release?: string };

function Node({ n, d = 0, onSelect }: { n: TreeNode; d?: number; onSelect: (n: TreeNode) => void }) {
  const [open, setOpen] = useState(false);
  const [children, setChildren] = useState<TreeNode[]>([]);
  const [loading, setLoading] = useState(false);

  async function toggle() {
    onSelect(n);
    if (!n.has_children) return;
    if (!open && children.length === 0) {
      try {
        setLoading(true);
        const response = await api.get<TreeNode[]>('/tree/children', { params: { parent_id: n.id } });
        setChildren(response.data);
      } catch (error) {
        console.error('Failed to load tree children:', error);
      } finally {
        setLoading(false);
      }
    }
    setOpen(v => !v);
  }

  return <>
    <div className="node" style={{ paddingLeft: 12 + d * 18 }} onClick={toggle}>
      <span className="node-toggle">
        {loading ? '…' : n.has_children ? (open ? '▼' : '▶') : '•'}
      </span>
      <span>{n.label}</span>
    </div>
    {open && children.map(child => <Node key={child.id} n={child} d={d + 1} onSelect={onSelect} />)}
  </>;
}

function App() {
  const [root, setRoot] = useState<TreeNode[]>([]);
  const [tab, setTab] = useState('Overview');
  const [rows, setRows] = useState<TDoc[]>([]);
  const [selected, setSelected] = useState<TreeNode | null>(null);
  const [status, setStatus] = useState('Connecting…');
  const [syncing, setSyncing] = useState(false);

  useEffect(() => {
    api.get('/health').then(() => setStatus('API connected')).catch(() => setStatus('API offline'));
    api.get<TreeNode[]>('/tree/root').then(r => setRoot(r.data)).catch(e => console.error('Failed to load tree:', e));
  }, []);

  useEffect(() => {
    if (tab !== 'TDocs') return;
    const params = selected?.id?.startsWith('meeting:') ? { meeting_id: selected.id.slice(8) } : {};
    api.get<TDoc[]>('/tdocs', { params }).then(r => setRows(r.data)).catch(e => console.error('Failed to load TDocs:', e));
  }, [tab, selected]);

  async function sync() {
    try {
      setSyncing(true);
      await api.post('/sync');
      setStatus('Sync started');
    } catch (e) {
      console.error(e);
      setStatus('Sync failed');
    } finally {
      setSyncing(false);
    }
  }

  const tabs = ['Overview', 'TDocs', 'Documents', 'Changes', 'Relations', 'Graph', 'AI'];

  return <div className="app">
    <header><b>3GPP EXPLORER <small>V3</small></b><div className="header-right"><span className="status">{status}</span><button onClick={sync} disabled={syncing}>{syncing ? 'Syncing…' : '⟳ Sync'}</button></div></header>
    <main>
      <aside>
        <div className="filter">🔍 Filter tree</div>
        {root.length ? root.map(n => <Node key={n.id} n={n} onSelect={setSelected} />) : <div className="tree-empty">No tree data available.</div>}
      </aside>
      <section>
        <div className="crumb">3GPP › {selected?.label ?? 'RAN › Meeting'}</div>
        <nav>{tabs.map(x => <button key={x} className={tab === x ? 'active' : ''} onClick={() => setTab(x)}>{x}</button>)}</nav>
        <div className="panel">
          {tab === 'TDocs' ? <div className="grid ag-theme-quartz">
            <AgGridReact<TDoc>
              rowData={rows}
              columnDefs={[
                { field: 'id', headerName: 'TDoc', pinned: 'left' },
                { field: 'title', headerName: 'Title', flex: 2 },
                { field: 'source_company', headerName: 'Source' },
                { field: 'agenda', headerName: 'Agenda' },
                { field: 'doc_type', headerName: 'Type' },
                { field: 'release', headerName: 'Release' }
              ]}
              pagination paginationPageSize={50}
            />
          </div> : <div className="empty"><h2>{tab}</h2><p>{selected ? `Selected: ${selected.label}` : 'Select a meeting from the tree.'}</p></div>}
        </div>
      </section>
    </main>
    <footer>Scheduler: 00:00 / 06:00 / 12:00 / 18:00 IST · API :8000 · DB PostgreSQL</footer>
  </div>;
}

createRoot(document.getElementById('root')!).render(<React.StrictMode><App /></React.StrictMode>);
