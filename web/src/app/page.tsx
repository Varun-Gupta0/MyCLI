'use client'

import React, { useState, useEffect } from 'react'
import axios from 'axios'
import FileTree from '@/components/FileTree'
import CodeEditor from '@/components/Editor'
import ChatPanel from '@/components/ChatPanel'
import Terminal from '@/components/Terminal'
import { Layout, Maximize2, Minimize2, PanelLeft, PanelRight, Code } from 'lucide-react'

export default function IDEPage() {
  const [activeFile, setActiveFile] = useState<string | null>(null)
  const [fileContent, setFileContent] = useState('')
  const [terminalLogs, setTerminalLogs] = useState<string[]>([])
  const [showExplorer, setShowExplorer] = useState(true)
  const [showAssistant, setShowAssistant] = useState(true)
  const [showTerminal, setShowTerminal] = useState(false)
  const [mounted, setMounted] = useState(false)

  useEffect(() => {
    setMounted(true)
  }, [])

  if (!mounted) return null

  const handleFileSelect = async (path: string) => {
    try {
      const res = await axios.get(`http://localhost:8000/api/files/read?path=${path}`)
      setActiveFile(path)
      setFileContent(res.data.content)
      setTerminalLogs((prev) => [...prev, `Opened file: ${path}`])
    } catch (err) {
      console.error('Failed to read file:', err)
    }
  }

  const handleEditorChange = (value: string | undefined) => {
    if (value !== undefined) setFileContent(value)
  }

  return (
    <main className="flex h-screen w-screen flex-col bg-[#0b0b0b] text-gray-300 font-sans selection:bg-blue-500/30">
      {/* Header */}
      <header className="flex h-11 items-center justify-between border-b border-white/5 bg-[#121212] px-4 shadow-sm z-50">
        <div className="flex items-center space-x-6">
          <div className="flex items-center space-x-2">
            <div className="h-3 w-3 rounded-full bg-blue-500 shadow-[0_0_8px_rgba(59,130,246,0.5)]"></div>
            <div className="text-sm font-bold tracking-tight text-white">MY CLI <span className="text-gray-500 font-light">IDE</span></div>
          </div>
          <div className="h-4 w-[1px] bg-white/10"></div>
          <div className="text-[11px] text-gray-400 font-mono bg-white/5 px-2 py-0.5 rounded truncate max-w-[300px]">
            {activeFile || 'No file selected'}
          </div>
        </div>
        <div className="flex items-center space-x-1">
          <button 
            onClick={() => setShowExplorer(!showExplorer)} 
            className={`p-1.5 rounded-md transition-all ${showExplorer ? 'bg-blue-500/10 text-blue-400' : 'text-gray-500 hover:bg-white/5'}`}
            title="Toggle Explorer"
          >
            <PanelLeft size={16} />
          </button>
          <button 
            onClick={() => setShowTerminal(!showTerminal)} 
            className={`p-1.5 rounded-md transition-all ${showTerminal ? 'bg-blue-500/10 text-blue-400' : 'text-gray-500 hover:bg-white/5'}`}
            title="Toggle Terminal"
          >
            <Layout size={16} />
          </button>
          <button 
            onClick={() => setShowAssistant(!showAssistant)} 
            className={`p-1.5 rounded-md transition-all ${showAssistant ? 'bg-blue-500/10 text-blue-400' : 'text-gray-500 hover:bg-white/5'}`}
            title="Toggle AI Assistant"
          >
            <PanelRight size={16} />
          </button>
        </div>
      </header>

      {/* Workspace */}
      <div className="flex flex-1 overflow-hidden p-2 gap-2">
        {/* Sidebar */}
        {showExplorer && (
          <aside className="w-60 flex-shrink-0 bg-[#121212] border border-white/5 rounded-xl overflow-hidden shadow-xl animate-in slide-in-from-left duration-200">
            <FileTree onFileSelect={handleFileSelect} activeFile={activeFile} />
          </aside>
        )}

        {/* Editor & Terminal Column */}
        <section className="flex flex-1 flex-col gap-2 overflow-hidden">
          <div className="flex-1 overflow-hidden bg-[#121212] border border-white/5 rounded-xl shadow-xl">
             {activeFile ? (
               <CodeEditor 
                content={fileContent} 
                language={activeFile.split('.').pop() || 'plaintext'} 
                onChange={handleEditorChange} 
               />
             ) : (
               <div className="flex h-full flex-col items-center justify-center space-y-4 opacity-30">
                 <div className="h-16 w-16 rounded-2xl border-2 border-dashed border-gray-500 flex items-center justify-center">
                    <Code size={32} />
                 </div>
                 <div className="text-xs font-medium uppercase tracking-widest text-center">
                    Select a file<br/>to start architecting
                 </div>
               </div>
             )}
          </div>
          
          {showTerminal && (
            <div className="h-44 flex-shrink-0 bg-[#121212] border border-white/5 rounded-xl overflow-hidden shadow-2xl animate-in slide-in-from-bottom duration-200">
              <Terminal />
            </div>
          )}
        </section>

        {/* AI Assistant */}
        {showAssistant && (
          <aside className="w-80 flex-shrink-0 bg-[#121212] border border-white/5 rounded-xl overflow-hidden shadow-xl animate-in slide-in-from-right duration-200">
            <ChatPanel activeFile={activeFile} fileContent={fileContent} />
          </aside>
        )}
      </div>

      {/* Footer */}
      <footer className="flex h-6 items-center border-t border-white/5 bg-[#121212] px-4 text-[10px] text-gray-500 select-none">
        <div className="flex items-center space-x-4">
          <div className="flex items-center space-x-1">
             <div className="h-1.5 w-1.5 rounded-full bg-green-500 animate-pulse"></div>
             <span>System Online</span>
          </div>
          <span>UTF-8</span>
          <span className="text-gray-400">Ln 1, Col 1</span>
        </div>
        <div className="flex-1"></div>
        <div className="font-bold tracking-widest uppercase text-blue-500/80">Alpha Release</div>
      </footer>
    </main>
  )
}
