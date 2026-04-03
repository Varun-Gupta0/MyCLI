'use client'

import React, { useState, useEffect } from 'react'
import axios from 'axios'
import { Folder, File, ChevronRight, ChevronDown } from 'lucide-react'

interface FileItemData {
  name: string
  path: string
  type: 'file' | 'directory'
  children?: FileItemData[]
}

interface FileTreeProps {
  onFileSelect: (path: string) => void
  activeFile: string | null
}

// Sub-component to handle its own state and avoid hook violations
function FileNode({ 
  item, 
  depth = 0, 
  onFileSelect,
  activeFile
}: { 
  item: FileItemData; 
  depth?: number; 
  onFileSelect: (path: string) => void;
  activeFile: string | null;
}) {
  const [isOpen, setIsOpen] = useState(false)
  const isActive = activeFile === item.path

  if (item.type === 'directory') {
    return (
      <div key={item.path}>
        <div
          className="group flex cursor-pointer items-center py-1.5 hover:bg-white/5 transition-all"
          style={{ paddingLeft: `${depth * 12 + 12}px` }}
          onClick={() => setIsOpen(!isOpen)}
        >
          <div className="w-4 h-4 mr-1 flex items-center justify-center opacity-40 group-hover:opacity-100 transition-opacity">
            {isOpen ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
          </div>
          <Folder size={14} className={`mr-2 transition-colors ${isOpen ? 'text-blue-400' : 'text-gray-500 opacity-70 group-hover:opacity-100'}`} />
          <span className={`text-[13px] select-none transition-colors ${isOpen ? 'text-gray-100 font-medium' : 'text-gray-400 group-hover:text-gray-200'}`}>{item.name}</span>
        </div>
        {isOpen && 
          item.children?.map((child) => (
            <FileNode 
              key={child.path} 
              item={child} 
              depth={depth + 1} 
              onFileSelect={onFileSelect}
              activeFile={activeFile} 
            />
          ))
        }
      </div>
    )
  }

  const isCurrentFile = isActive && item.path === item.path // Wait, isActive is passed from parent but needs logic
  
  return (
    <div
      key={item.path}
      className={`group flex cursor-pointer items-center py-1.5 transition-all border-l-2 ${isActive ? 'bg-blue-500/10 border-blue-500' : 'hover:bg-white/5 border-transparent'}`}
      style={{ paddingLeft: `${depth * 12 + 12}px` }}
      onClick={() => onFileSelect(item.path)}
    >
      <File size={14} className={`mr-2 transition-colors ${isActive ? 'text-blue-400' : 'text-gray-500 group-hover:text-gray-400'}`} />
      <span className={`text-[13px] select-none ${isActive ? 'text-blue-100 font-semibold' : 'text-gray-400 group-hover:text-gray-200 font-normal'}`}>{item.name}</span>
    </div>
  )
}

export default function FileTree({ onFileSelect, activeFile }: FileTreeProps) {
  const [tree, setTree] = useState<FileItemData[]>([])
  const [loading, setLoading] = useState(true)
  const [mounted, setMounted] = useState(false)

  // Guard for hydration
  useEffect(() => {
    setMounted(true)
    const fetchTree = async () => {
      try {
        const res = await axios.get('http://localhost:8000/api/files/list')
        setTree(res.data)
      } catch (err) {
        console.error('Failed to fetch file tree:', err)
      } finally {
        setLoading(false)
      }
    }
    fetchTree()
  }, [])

  if (!mounted) return null

  return (
    <div className="h-full w-full overflow-y-auto bg-[#121212] py-4 custom-scrollbar">
      <div className="mb-4 px-4 text-[10px] font-black uppercase tracking-[0.2em] text-gray-600 select-none">Project Files</div>
      {loading ? (
        <div className="px-4 space-y-2">
            {[1,2,3,4].map(i => <div key={i} className="h-4 bg-white/5 rounded w-3/4 animate-pulse"></div>)}
        </div>
      ) : (
        <div className="space-y-0.5">
            {tree.map((item) => (
              <FileNode key={item.path} item={item} onFileSelect={onFileSelect} activeFile={activeFile} />
            ))}
        </div>
      )}
    </div>
  )
}
