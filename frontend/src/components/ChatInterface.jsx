/**
 * ChatInterface - ChatGPT-style chat with integrated file upload
 */
import { useState, useRef, useEffect } from 'react';
import { Button } from './ui/button';
import { Send, Bot, User, Loader2, Plus, X, File, CheckCircle2, AlertCircle } from 'lucide-react';
import { cn } from '@/lib/utils';
import { Badge } from './ui/badge';
import { Alert, AlertDescription } from './ui/alert';

export default function ChatInterface() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const [uploadedFiles, setUploadedFiles] = useState([]);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadError, setUploadError] = useState(null);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);
  const fileInputRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleFileSelect = async (e) => {
    const files = Array.from(e.target.files);
    if (files.length === 0) return;

    setIsUploading(true);
    setUploadError(null);

    for (const file of files) {
      if (!file.name.match(/\.(csv|xlsx|xls)$/i)) {
        setUploadError(`Invalid file type: ${file.name}. Only CSV and Excel files are allowed.`);
        continue;
      }

      if (file.size > 50 * 1024 * 1024) {
        setUploadError(`File too large: ${file.name}. Maximum size is 50MB.`);
        continue;
      }

      await uploadFile(file);
    }

    setIsUploading(false);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const uploadFile = async (file) => {
    const formData = new FormData();
    formData.append('file', file);

    try {
      const baseUrl = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
      const response = await fetch(`${baseUrl}/api/v1/upload`, {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Upload failed');
      }

      const result = await response.json();
      
      setUploadedFiles((prev) => [
        ...prev,
        {
          id: result.file_id || Date.now(),
          name: file.name,
          size: file.size,
          status: result.status || 'processing',
          records: result.records_processed || 0,
          uploadedAt: new Date(),
        },
      ]);
    } catch (error) {
      setUploadError(error.message || 'Upload failed');
    }
  };

  const removeFile = (id) => {
    setUploadedFiles((prev) => prev.filter((f) => f.id !== id));
  };

  const handleSend = async () => {
    if ((!input.trim() && uploadedFiles.length === 0) || loading) return;

    const userMessage = {
      role: 'user',
      content: input || 'Uploaded files for analysis',
      files: uploadedFiles.map((f) => ({ name: f.name, id: f.id })),
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setUploadedFiles([]);
    setLoading(true);

    try {
      const baseUrl = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
      const response = await fetch(`${baseUrl}/api/v1/chat/query`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          query: userMessage.content,
          session_id: sessionId,
        }),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Chat request failed');
      }

      const data = await response.json();

      if (!sessionId && data.session_id) {
        setSessionId(data.session_id);
      }

      // Handle clarification needed
      if (data.needs_clarification && data.clarification) {
        const clarificationMessage = {
          role: 'assistant',
          content: data.clarification.message || 'I need more information to help you better.',
          clarification: data.clarification,
          timestamp: new Date(),
        };
        setMessages((prev) => [...prev, clarificationMessage]);
        return;
      }

      // Handle normal response
      const botMessage = {
        role: 'assistant',
        content: data.insight?.summary || data.message || 'I processed your query.',
        insight: data.insight,
        follow_ups: data.follow_up_options?.map((opt) => typeof opt === 'string' ? opt : opt.query || opt.label) || [],
        timestamp: new Date(),
      };

      setMessages((prev) => [...prev, botMessage]);
    } catch (error) {
      const errorMessage = {
        role: 'assistant',
        content: `Error: ${error.message}. Please make sure the backend is running on http://localhost:8000`,
        isError: true,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setLoading(false);
      inputRef.current?.focus();
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  useEffect(() => {
    if (inputRef.current) {
      inputRef.current.style.height = 'auto';
      inputRef.current.style.height = `${Math.min(inputRef.current.scrollHeight, 128)}px`;
    }
  }, [input]);

  const formatFileSize = (bytes) => {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  };

  return (
    <div className="h-full flex flex-col bg-background">
      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto p-4 space-y-6 min-h-0">
        {messages.length === 0 && (
          <div className="flex items-center justify-center h-full text-center">
            <div className="space-y-4 max-w-md">
              <div className="w-16 h-16 mx-auto bg-primary/10 rounded-full flex items-center justify-center">
                <Bot className="h-8 w-8 text-primary" />
              </div>
              <h2 className="text-2xl font-semibold">How can I help you today?</h2>
              <p className="text-muted-foreground">
                Ask me anything about your medical inquiry data or upload files for analysis
              </p>
            </div>
          </div>
        )}

        {messages.map((message, index) => (
          <div
            key={index}
            className={cn(
              'flex gap-4 max-w-3xl mx-auto',
              message.role === 'user' ? 'justify-end' : 'justify-start'
            )}
          >
            {message.role === 'assistant' && (
              <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center flex-shrink-0 mt-1">
                <Bot className="h-5 w-5 text-primary-foreground" />
              </div>
            )}
            <div
              className={cn(
                'rounded-2xl px-4 py-3 max-w-[85%]',
                message.role === 'user'
                  ? 'bg-primary text-primary-foreground'
                  : message.isError
                  ? 'bg-destructive/10 text-destructive border border-destructive/20'
                  : 'bg-muted'
              )}
            >
              <p className="text-sm whitespace-pre-wrap leading-relaxed">{message.content}</p>
              {message.files && message.files.length > 0 && (
                <div className="mt-2 pt-2 border-t border-border/50 space-y-1">
                  {message.files.map((file) => (
                    <div key={file.id} className="flex items-center gap-2 text-xs">
                      <File className="h-3 w-3" />
                      <span>{file.name}</span>
                    </div>
                  ))}
                </div>
              )}
              {message.insight && (
                <div className="mt-2 pt-2 border-t border-border/50">
                  <Badge variant="outline" className="text-xs mb-1">
                    {message.insight.category || 'Insight'}
                  </Badge>
                  {message.insight.confidence_score && (
                    <p className="text-xs text-muted-foreground mt-1">
                      Confidence: {(message.insight.confidence_score * 100).toFixed(0)}%
                    </p>
                  )}
                </div>
              )}
              {message.follow_ups && message.follow_ups.length > 0 && (
                <div className="mt-3 pt-2 border-t border-border/50">
                  <p className="text-xs font-medium mb-2">Follow-up questions:</p>
                  <div className="flex flex-wrap gap-2">
                    {message.follow_ups.slice(0, 3).map((followUp, idx) => (
                      <Button
                        key={idx}
                        variant="outline"
                        size="sm"
                        className="text-xs h-7"
                        onClick={() => setInput(followUp)}
                      >
                        {followUp}
                      </Button>
                    ))}
                  </div>
                </div>
              )}
              {message.clarification && message.clarification.options && (
                <div className="mt-3 pt-2 border-t border-border/50">
                  <p className="text-xs font-medium mb-2">Please choose:</p>
                  <div className="flex flex-col gap-2">
                    {message.clarification.options.map((option, idx) => (
                      <Button
                        key={idx}
                        variant="outline"
                        size="sm"
                        className="text-xs h-8 justify-start"
                        onClick={() => {
                          setInput(option.query);
                          setTimeout(() => handleSend(), 100);
                        }}
                      >
                        {option.label}
                      </Button>
                    ))}
                  </div>
                </div>
              )}
            </div>
            {message.role === 'user' && (
              <div className="w-8 h-8 rounded-full bg-muted flex items-center justify-center flex-shrink-0 mt-1">
                <User className="h-5 w-5 text-muted-foreground" />
              </div>
            )}
          </div>
        ))}

        {loading && (
          <div className="flex gap-4 justify-start max-w-3xl mx-auto">
            <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center flex-shrink-0">
              <Bot className="h-5 w-5 text-primary-foreground" />
            </div>
            <div className="bg-muted rounded-2xl px-4 py-3">
              <Loader2 className="h-4 w-4 animate-spin" />
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Uploaded Files Preview */}
      {uploadedFiles.length > 0 && (
        <div className="border-t px-4 py-2 bg-muted/50">
          <div className="max-w-3xl mx-auto flex flex-wrap gap-2">
            {uploadedFiles.map((file) => (
              <div
                key={file.id}
                className="flex items-center gap-2 px-3 py-1.5 bg-background border rounded-lg text-sm"
              >
                <File className="h-4 w-4 text-muted-foreground" />
                <span className="text-xs">{file.name}</span>
                <span className="text-xs text-muted-foreground">
                  ({formatFileSize(file.size)})
                </span>
                {file.status === 'processing' ? (
                  <Loader2 className="h-3 w-3 animate-spin text-muted-foreground" />
                ) : (
                  <CheckCircle2 className="h-3 w-3 text-green-600" />
                )}
                <Button
                  variant="ghost"
                  size="sm"
                  className="h-5 w-5 p-0"
                  onClick={() => removeFile(file.id)}
                >
                  <X className="h-3 w-3" />
                </Button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Error Alert */}
      {uploadError && (
        <div className="px-4 py-2">
          <Alert variant="destructive" className="max-w-3xl mx-auto">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription className="text-sm">{uploadError}</AlertDescription>
          </Alert>
        </div>
      )}

      {/* Input Area - ChatGPT Style */}
      <div className="border-t bg-background">
        <div className="max-w-3xl mx-auto p-4">
          <div className="relative flex items-end gap-2 bg-muted rounded-2xl border border-border focus-within:border-primary transition-colors">
            {/* File Upload Button */}
            <Button
              variant="ghost"
              size="icon"
              className="absolute left-2 bottom-2 h-8 w-8 rounded-lg"
              onClick={() => fileInputRef.current?.click()}
              disabled={isUploading || loading}
            >
              <Plus className="h-4 w-4" />
            </Button>
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv,.xlsx,.xls"
              onChange={handleFileSelect}
              className="hidden"
              multiple
            />

            {/* Text Input */}
            <textarea
              ref={inputRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyPress}
              placeholder="Message Medical AI..."
              disabled={loading || isUploading}
              rows={1}
              className="flex-1 resize-none bg-transparent border-0 focus:outline-none px-12 py-3 text-sm placeholder:text-muted-foreground max-h-32 overflow-y-auto"
              style={{ minHeight: '24px' }}
            />

            {/* Send Button */}
            <Button
              onClick={handleSend}
              disabled={loading || (!input.trim() && uploadedFiles.length === 0) || isUploading}
              size="icon"
              className="absolute right-2 bottom-2 h-8 w-8 rounded-lg"
            >
              {loading ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Send className="h-4 w-4" />
              )}
            </Button>
          </div>
          <p className="text-xs text-muted-foreground text-center mt-2">
            Medical AI can make mistakes. Check important info.
          </p>
        </div>
      </div>
    </div>
  );
}
