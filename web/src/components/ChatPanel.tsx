'use client';

import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { Send, Bot, Loader2 } from 'lucide-react';

interface Message {
  role: 'user' | 'assistant' | 'error';
  content: string;
}

interface ChatPanelProps {
  activeFile: string | null;
  fileContent: string;
}

export default function ChatPanel({ activeFile, fileContent }: ChatPanelProps) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const sendMessage = async () => {
    if (!input.trim() || isLoading) return;

    const userMessage: Message = { role: 'user', content: input };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    try {
      const response = await axios.post('http://localhost:8000/chat', {
        message: input
      });

      const data = response.data;

      if (data.error) {
        setMessages(prev => [...prev, { 
          role: 'error', 
          content: `${data.error}: ${data.details}` 
        }]);
      } else {
        const aiContent = data.choices?.[0]?.message?.content || 'No response from AI.';
        setMessages(prev => [...prev, { role: 'assistant', content: aiContent }]);
      }
    } catch (error: any) {
      console.error('Chat error:', error);
      const errorMessage = error.response?.data?.detail || error.message || 'Failed to connect to backend.';
      setMessages(prev => [...prev, { role: 'error', content: errorMessage }]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex h-full flex-col bg-[#121212]">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-white/5 bg-[#181818] p-4">
        <div className="flex items-center space-x-2">
          <div className="h-2 w-2 rounded-full bg-blue-500 animate-pulse"></div>
          <span className="text-[11px] font-black uppercase tracking-[0.2em] text-white/40">OpenRouter Integration</span>
        </div>
        {isLoading && <Loader2 size={12} className="animate-spin text-blue-500" />}
      </div>
      
      {/* Messages area */}
      <div className="flex-1 overflow-y-auto p-4 space-y-6 custom-scrollbar">
        {messages.length === 0 && (
          <div className="flex h-full flex-col items-center justify-center space-y-4 opacity-10">
            <Bot size={48} />
            <div className="text-[10px] uppercase font-bold tracking-[0.3em] text-center">Connection Verified<br/>Awaiting Instructions</div>
          </div>
        )}
        
        {messages.map((msg, idx) => (
          <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start gap-3'}`}>
            {msg.role !== 'user' && (
              <div className="h-6 w-6 rounded-lg bg-white/5 border border-white/10 flex items-center justify-center shrink-0 mt-1">
                <Bot size={14} className="text-white/40" />
              </div>
            )}
            <div className={`max-w-[85%] rounded-2xl px-4 py-2 text-sm leading-relaxed whitespace-pre-wrap ${
              msg.role === 'user' 
                ? 'bg-blue-600 text-white shadow-lg' 
                : msg.role === 'error'
                  ? 'bg-red-500/10 text-red-400 border border-red-500/20 font-mono text-xs'
                  : 'bg-white/5 text-white/80'
            }`}>
              {msg.content}
            </div>
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>

      {/* Input area */}
      <div className="p-4 bg-[#181818] border-t border-white/5">
        <div className="relative group">
          <textarea
            className="w-full resize-none rounded-xl bg-[#0b0b0b] p-4 pr-12 text-[13px] text-white placeholder-white/10 transition-all focus:outline-none focus:ring-1 focus:ring-blue-500/30 border border-white/5"
            rows={3}
            placeholder={isLoading ? "Querying OpenRouter..." : "Send a message..."}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && (e.preventDefault(), sendMessage())}
            disabled={isLoading}
          />
          <button
            onClick={sendMessage}
            disabled={!input.trim() || isLoading}
            className={`absolute bottom-4 right-4 rounded-lg p-2 transition-all ${
              !input.trim() || isLoading ? 'text-white/10' : 'text-blue-500 hover:text-blue-400 hover:bg-blue-500/10'
            }`}
          >
            <Send size={18} />
          </button>
        </div>
      </div>
    </div>
  );
}
