'use client'

import React, { useState, useRef, useEffect } from 'react'
import axios from 'axios'
import { Terminal as TerminalIcon, Play, Trash2 } from 'lucide-react'

export default function Terminal() {
  const [input, setInput] = useState('')
  const [output, setOutput] = useState<string[]>([])
  const [isRunning, setIsRunning] = useState(false)
  const scrollRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight
    }
  }, [output])

  const runCommand = async () => {
    if (!input.trim() || isRunning) return
    
    setIsRunning(true)
    setOutput(prev => [...prev, `> ${input}`])
    
    try {
      const res = await axios.post('http://localhost:8000/api/terminal/run', {
        command: input,
        cwd: "."
      })
      
      const newOutput: string[] = []
      if (res.data.stdout) newOutput.push(res.data.stdout)
      if (res.data.stderr) newOutput.push(`Error: ${res.data.stderr}`)
      if (res.data.exitCode !== 0 && !res.data.stderr) newOutput.push(`Exit code: ${res.data.exitCode}`)
      
      setOutput(prev => [...prev, ...newOutput])
    } catch (err: any) {
      setOutput(prev => [...prev, `Fatal: ${err.response?.data?.detail || err.message}`])
    } finally {
      setIsRunning(false)
      setInput('')
    }
  }

  const clearTerminal = () => setOutput([])

  return (
    <div className="h-full flex flex-col bg-[#0c0c0c] border-t border-white/5 overflow-hidden">
      <div className="flex items-center justify-between px-4 py-2 bg-[#141414] border-b border-white/5">
        <div className="flex items-center gap-2 text-white/40">
          <TerminalIcon size={14} />
          <span className="text-[10px] uppercase font-bold tracking-wider">Terminal</span>
        </div>
        <button 
          onClick={clearTerminal}
          className="p-1 hover:bg-white/5 rounded text-white/20 hover:text-white/60 transition-colors"
          title="Clear Terminal"
        >
          <Trash2 size={12} />
        </button>
      </div>
      
      <div 
        ref={scrollRef}
        className="flex-1 p-3 font-mono text-[13px] overflow-y-auto space-y-1 custom-scrollbar"
      >
        {output.map((line, i) => (
          <div key={i} className={line.startsWith('>') ? 'text-blue-400 mt-2' : 'text-gray-300'}>
            <pre className="whitespace-pre-wrap font-mono">{line}</pre>
          </div>
        ))}
        {isRunning && (
          <div className="flex items-center gap-2 text-white/20 font-mono text-xs">
            <span className="animate-spin text-blue-500">○</span>
            Running...
          </div>
        )}
        {output.length === 0 && !isRunning && (
          <div className="h-full flex items-center justify-center text-white/10 italic text-xs">
            No terminal output
          </div>
        )}
      </div>

      <div className="p-2 bg-[#111111] border-t border-white/5 flex gap-2 items-center">
        <span className="text-green-500 font-mono text-sm font-bold ml-2">❯</span>
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && runCommand()}
          placeholder="Run a command..."
          className="flex-1 bg-transparent border-none focus:outline-none text-white font-mono text-sm placeholder:text-white/10"
          disabled={isRunning}
        />
        <button 
          onClick={runCommand}
          disabled={isRunning || !input.trim()}
          className="p-2 hover:bg-blue-600/20 rounded-lg text-white/40 hover:text-blue-400 disabled:opacity-0 transition-all"
        >
          <Play size={14} />
        </button>
      </div>
    </div>
  )
}
