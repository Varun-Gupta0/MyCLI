'use client'

import React, { useState, useEffect } from 'react'
import Editor from '@monaco-editor/react'

interface CodeEditorProps {
  content: string
  language: string
  onChange: (value: string | undefined) => void
}

export default function CodeEditor({ content, language, onChange }: CodeEditorProps) {
  return (
    <div className="h-full w-full border-r border-gray-700 bg-[#1e1e1e]">
      <Editor
        height="100%"
        defaultLanguage={language || 'typescript'}
        defaultValue={content}
        value={content}
        theme="vs-dark"
        onChange={onChange}
        options={{
          minimap: { enabled: true },
          fontSize: 14,
          scrollBeyondLastLine: false,
          automaticLayout: true,
          padding: { top: 10 },
        }}
      />
    </div>
  )
}
