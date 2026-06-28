/**
 * 知识库管理页：左侧知识库列表，右侧文档列表 + 检索 + 录入。
 */
import { useEffect, useState } from 'react';
import { kbApi } from '@/api/client';
import type { KBDoc, KBMeta } from '@/types';

export default function KBManagePage() {
  const [metas, setMetas] = useState<KBMeta[]>([]);
  const [active, setActive] = useState<string | null>(null);
  const [docs, setDocs] = useState<KBDoc[]>([]);
  const [query, setQuery] = useState('');
  const [searchHits, setSearchHits] = useState<any[]>([]);

  // 录入表单
  const [ingestKb, setIngestKb] = useState('kb_policy');
  const [ingestTitle, setIngestTitle] = useState('');
  const [ingestContent, setIngestContent] = useState('');
  const [ingestMsg, setIngestMsg] = useState<string | null>(null);

  useEffect(() => {
    kbApi.meta().then((m) => {
      setMetas(m);
      if (m.length) setActive(m[0].kb);
    });
  }, []);

  useEffect(() => {
    if (active) kbApi.docs(active).then(setDocs);
  }, [active]);

  const onSearch = async () => {
    if (!query.trim()) { setSearchHits([]); return; }
    const hits = await kbApi.search(query, active ?? undefined, 5);
    setSearchHits(hits);
  };

  const onIngest = async () => {
    if (!ingestTitle.trim() || !ingestContent.trim()) {
      setIngestMsg('⚠ 标题和内容必填'); return;
    }
    try {
      await kbApi.ingest({
        kb: ingestKb,
        title: ingestTitle,
        content: ingestContent,
        source: 'admin',
        permission_tag: ['student', 'teacher', 'staff', 'admin'],
      });
      setIngestMsg('✅ 录入成功，已重新索引');
      setIngestTitle(''); setIngestContent('');
      kbApi.meta().then(setMetas);
      if (active) kbApi.docs(active).then(setDocs);
    } catch (e: any) {
      setIngestMsg(`❌ ${e?.response?.data?.detail ?? e.message}`);
    }
  };

  return (
    <div style={{ display: 'flex', height: '100%' }}>
      {/* 左：知识库列表 */}
      <div style={{ width: 260, borderRight: '1px solid var(--border)', background: '#fff', overflowY: 'auto' }}>
        <div style={{ padding: '14px 18px', fontSize: 15, fontWeight: 600, borderBottom: '1px solid var(--border)' }}>
          📚 知识库
        </div>
        {metas.map((m) => (
          <div
            key={m.kb}
            onClick={() => { setActive(m.kb); setSearchHits([]); }}
            style={{
              padding: '12px 18px', cursor: 'pointer',
              borderBottom: '1px solid var(--border)',
              background: active === m.kb ? 'var(--primary-light)' : 'transparent',
            }}
          >
            <div style={{ fontWeight: 600 }}>{m.icon} {m.name}</div>
            <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>
              {m.actual_chunks} chunks · 更新频率 {m.freq}
            </div>
          </div>
        ))}
      </div>

      {/* 右：文档列表 + 检索 + 录入 */}
      <div style={{ flex: 1, overflowY: 'auto', padding: 24 }}>
        {/* 检索区 */}
        <div className="card" style={{ marginBottom: 18 }}>
          <h4 style={{ marginTop: 0 }}>🔍 检索测试</h4>
          <div style={{ display: 'flex', gap: 8 }}>
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && onSearch()}
              placeholder="试试「选课」「图书馆开放时间」「经费报销」"
              style={{ flex: 1, padding: '8px 12px', border: '1px solid var(--border)', borderRadius: 6 }}
            />
            <button className="btn" onClick={onSearch}>检索</button>
          </div>
          {searchHits.length > 0 && (
            <div style={{ marginTop: 12 }}>
              {searchHits.map((h: any) => (
                <div key={h.doc_id} style={{ padding: 10, marginBottom: 8, border: '1px solid var(--border)', borderRadius: 6 }}>
                  <div style={{ fontWeight: 600 }}>{h.title}</div>
                  <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>{h.source} · score {h.score}</div>
                  <div style={{ fontSize: 13, marginTop: 4 }}>{h.snippet}</div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* 文档列表 */}
        <div className="card" style={{ marginBottom: 18 }}>
          <h4 style={{ marginTop: 0 }}>📄 文档列表 <span style={{ fontSize: 12, color: 'var(--text-secondary)' }}>({docs.length})</span></h4>
          {docs.length === 0 && <div style={{ color: 'var(--text-secondary)' }}>暂无文档</div>}
          {docs.map((d) => (
            <div key={d.doc_id} style={{ padding: '10px 0', borderBottom: '1px dashed var(--border)' }}>
              <div style={{ fontWeight: 600 }}>{d.title}</div>
              <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>
                <code>{d.doc_id}</code> · 来源 {d.source} · 更新 {new Date(d.updated_at).toLocaleString()}
              </div>
              <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>{d.snippet}</div>
            </div>
          ))}
        </div>

        {/* 录入 */}
        <div className="card">
          <h4 style={{ marginTop: 0 }}>➕ 录入新文档</h4>
          <div style={{ display: 'grid', gridTemplateColumns: '160px 1fr', gap: 10 }}>
            <select value={ingestKb} onChange={(e) => setIngestKb(e.target.value)} style={selStyle}>
              {metas.map((m) => <option key={m.kb} value={m.kb}>{m.name}</option>)}
            </select>
            <input value={ingestTitle} onChange={(e) => setIngestTitle(e.target.value)} placeholder="标题" style={selStyle} />
          </div>
          <textarea
            value={ingestContent} onChange={(e) => setIngestContent(e.target.value)}
            placeholder="正文内容（512 token 自动分块）"
            style={{ ...selStyle, width: '100%', marginTop: 8, minHeight: 100, fontFamily: 'inherit' }}
          />
          <div style={{ marginTop: 8 }}>
            <button className="btn" onClick={onIngest}>提交并重新索引</button>
            {ingestMsg && <span style={{ marginLeft: 12, fontSize: 13 }}>{ingestMsg}</span>}
          </div>
        </div>
      </div>
    </div>
  );
}

const selStyle: React.CSSProperties = {
  padding: '8px 12px',
  border: '1px solid var(--border)',
  borderRadius: 6,
  fontSize: 14,
};
