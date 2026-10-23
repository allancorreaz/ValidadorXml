import React, { useState } from 'react';
import { ShieldCheck, AlertTriangle, CheckCircle2, Zap, RefreshCw, FileCode } from 'lucide-react';

interface ErroSefaz {
  codigo: string;
  titulo: string;
  categoria: string;
  causa: string;
  correcao_erp: string;
  auto_fix_possivel: boolean;
}

export default function SefazValidatorUI() {
  const [xmlContent, setXmlContent] = useState<string>('');
  const [uf, setUf] = useState<string>('SP');
  const [status, setStatus] = useState<string>('Aguardando análise');
  const [erros, setErros] = useState<ErroSefaz[]>([]);
  const [loading, setLoading] = useState<boolean>(false);

  const executarValidacao = async () => {
    if (!xmlContent.trim()) {
      alert('Cole o conteúdo XML antes de validar.');
      return;
    }

    setLoading(true);
    try {
      const response = await fetch('http://localhost:8000/api/validar', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ xml_content: xmlContent, uf })
      });
      const data = await response.json();
      setStatus(data.status);
      setErros(data.erros || []);
    } catch (err) {
      alert('Erro ao conectar com o backend Python. Verifique se o FastAPI está rodando.');
    } finally {
      setLoading(false);
    }
  };

  const executarAutoFix = async () => {
    if (!xmlContent.trim()) return;
    try {
      const response = await fetch('http://localhost:8000/api/autofix', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ xml_content: xmlContent })
      });
      const data = await response.json();
      setXmlContent(data.xml_corrigido);
      alert(data.mensagem);
      executarValidacao();
    } catch (err) {
      alert('Erro ao executar Auto-Fix.');
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 py-8">
      {/* Header */}
      <header className="border-b border-slate-800 pb-6 mb-8 flex justify-between items-center">
        <div className="flex items-center space-x-3">
          <div className="bg-indigo-600 p-2.5 rounded-xl text-white shadow-lg shadow-indigo-500/30">
            <Zap className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight">Validador SEFAZ Pro</h1>
            <p className="text-xs text-slate-400">React + TypeScript + Tailwind + Python FastAPI</p>
          </div>
        </div>
        <div className="flex items-center space-x-2 bg-emerald-500/10 border border-emerald-500/20 px-3 py-1.5 rounded-full text-xs text-emerald-400">
          <span className="w-2 h-2 bg-emerald-400 rounded-full animate-pulse"></span>
          <span>Ambiente Seguro ICP-Brasil</span>
        </div>
      </header>

      {/* Grid Principal */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        
        {/* Painel Esquerdo: Entrada */}
        <section className="lg:col-span-5 space-y-6">
          <div className="bg-cardbg border border-slate-800 rounded-2xl p-6 shadow-xl">
            <div className="flex justify-between items-center mb-3">
              <label className="text-sm font-semibold flex items-center space-x-2">
                <FileCode className="w-4 h-4 text-indigo-400" />
                <span>XML da Nota Fiscal</span>
              </label>
              <select 
                value={uf} 
                onChange={(e) => setUf(e.target.value)}
                className="bg-slate-900 border border-slate-700 text-xs rounded-lg px-2 py-1.5 text-slate-300 focus:outline-none focus:border-indigo-500"
              >
                {['SP', 'MG', 'RJ', 'RS', 'PR', 'SC', 'BA', 'GO'].map((estado) => (
                  <option key={estado} value={estado}>UF: {estado}</option>
                ))}
              </select>
            </div>

            <textarea 
              value={xmlContent}
              onChange={(e) => setXmlContent(e.target.value)}
              rows={14}
              className="w-full bg-slate-900 border border-slate-800 rounded-xl p-3 text-xs font-mono text-slate-200 focus:outline-none focus:border-indigo-500 transition shadow-inner"
              placeholder="Cole o código XML da NF-e / NFC-e aqui..."
            ></textarea>

            <div className="mt-4 flex gap-3">
              <button 
                onClick={executarValidacao}
                disabled={loading}
                className="flex-1 bg-indigo-600 hover:bg-indigo-500 text-white font-medium py-2.5 px-4 rounded-xl text-sm shadow-lg shadow-indigo-600/30 transition flex items-center justify-center space-x-2 disabled:opacity-50"
              >
                {loading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <ShieldCheck className="w-4 h-4" />}
                <span>{loading ? 'Analisando...' : 'Analisar e Diagnosticar'}</span>
              </button>
              
              <button 
                onClick={executarAutoFix}
                className="bg-emerald-600 hover:bg-emerald-500 text-white font-medium py-2.5 px-4 rounded-xl text-sm transition shadow-lg shadow-emerald-600/20 flex items-center space-x-1.5"
                title="Corrigir erros estruturais automaticamente"
              >
                <Zap className="w-4 h-4" />
                <span>Auto-Fix</span>
              </button>
            </div>
          </div>
        </section>

        {/* Painel Direito: Resultados e Guia ERP */}
        <section className="lg:col-span-7 space-y-6">
          <div className="bg-cardbg border border-slate-800 rounded-2xl p-6 shadow-xl min-h-[520px]">
            <div className="flex justify-between items-center mb-5 border-b border-slate-800 pb-4">
              <h2 className="text-sm font-semibold">Laudo de Diagnóstico & Guia de Correção no ERP</h2>
              <span className={`text-xs px-3 py-1 rounded-full font-medium ${
                status === 'Aprovado' ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' :
                status === 'Rejeitado' ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30' :
                'bg-slate-800 text-slate-400'
              }`}>
                {status.toUpperCase()}
              </span>
            </div>

            <div className="space-y-4">
              {erros.length === 0 ? (
                <div className="text-center py-24 text-slate-500">
                  <ShieldCheck className="w-12 h-12 mx-auto mb-3 opacity-30 text-indigo-400" />
                  <p className="text-sm">Nenhum documento analisado no momento.</p>
                  <p className="text-xs mt-1">Insira o XML ao lado para inspecionar regras estaduais e estrutura.</p>
                </div>
              ) : (
                erros.map((err, idx) => (
                  <div key={idx} className="bg-slate-900 border border-slate-800 rounded-xl p-5 space-y-3 shadow-md">
                    <div className="flex justify-between items-start">
                      <div>
                        <span className="text-xs font-mono bg-rose-500/20 text-rose-300 px-2.5 py-0.5 rounded-md font-semibold">
                          Rejeição {err.codigo}
                        </span>
                        <h3 className="font-bold text-sm text-slate-100 mt-2">{err.titulo}</h3>
                      </div>
                      <span className="text-xs bg-slate-800 text-slate-300 px-2.5 py-1 rounded-lg">
                        {err.categoria}
                      </span>
                    </div>

                    <p className="text-xs text-slate-300 leading-relaxed">
                      <strong>Causa Raiz:</strong> {err.causa}
                    </p>

                    <div className="bg-indigo-500/10 border border-indigo-500/20 p-3.5 rounded-xl text-xs text-indigo-300 leading-relaxed space-y-2">
                      <div><strong>🛠️ O que corrigir no ERP:</strong> {err.correcao_erp}</div>
                      {err.auto_fix_possivel && (
                        <div className="pt-2 border-t border-indigo-500/20 flex items-center justify-between">
                          <span className="text-emerald-400 font-medium">Correção instantânea disponível via Auto-Fix.</span>
                          <button 
                            onClick={executarAutoFix}
                            className="bg-emerald-600 hover:bg-emerald-500 text-white px-3 py-1 rounded-lg text-xs font-medium transition shadow"
                          >
                            Corrigir Agora
                          </button>
                        </div>
                      )}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </section>

      </div>
    </div>
  );
}