'use client'

import { useState, useRef, useEffect, useCallback } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { CardWatermark } from '@/components/ui/card-watermark'
import { Icons } from '@/components/ui/icons'
import { cn } from '@/lib/utils'
import { useSession } from 'next-auth/react'

// Audio configuration
const SAMPLE_RATE_INPUT = 16000 // 16kHz for sending to Gemini
const SAMPLE_RATE_OUTPUT = 24000 // 24kHz from Gemini
const CHUNK_SIZE = 4096

// Connection states
type ConnectionState = 'disconnected' | 'connecting' | 'connected' | 'error'

// Tool call result type
interface ToolCallResult {
  function: string
  args: Record<string, unknown>
  result: {
    success?: boolean
    error?: string
    tickets?: Array<{
      id: number
      title: string
      status: string
      priority: string
      assignee?: string
    }>
    ticket?: {
      id: number
      title: string
      status: string
      priority: string
      assignee?: string
      description?: string
    }
    employees?: Array<{
      id: number
      name: string
      department: string
      role: string
    }>
    message?: string
    count?: number
    total_tickets?: number
    by_status?: Record<string, number>
    by_priority?: Record<string, number>
    [key: string]: unknown
  }
}

// Message types from server
interface ServerMessage {
  type: 'audio' | 'text' | 'status' | 'interrupted' | 'pong' | 'tool_call'
  data: string | ToolCallResult | null
  message?: string
}

// Conversation message
interface Message {
  id: string
  role: 'user' | 'assistant' | 'tool'
  content: string
  timestamp: Date
  toolCall?: ToolCallResult
}

// Custom hook for voice assistant
function useVoiceAssistant() {
  const [connectionState, setConnectionState] =
    useState<ConnectionState>('disconnected')
  const [isListening, setIsListening] = useState(false)
  const [isSpeaking, setIsSpeaking] = useState(false)
  const [messages, setMessages] = useState<Message[]>([])
  const [audioLevel, setAudioLevel] = useState(0)
  const [error, setError] = useState<string | null>(null)

  const wsRef = useRef<WebSocket | null>(null)
  const audioContextRef = useRef<AudioContext | null>(null)
  const mediaStreamRef = useRef<MediaStream | null>(null)
  const processorRef = useRef<ScriptProcessorNode | null>(null)
  const analyserRef = useRef<AnalyserNode | null>(null)
  const audioQueueRef = useRef<Float32Array[]>([])
  const isPlayingRef = useRef(false)
  const animationFrameRef = useRef<number | null>(null)

  // Get WebSocket URL
  const getWsUrl = useCallback(() => {
    const basePath = process.env.NEXT_PUBLIC_API_URL || ''
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'

    // Handle different base path scenarios
    if (basePath.startsWith('http')) {
      const url = new URL(basePath)
      return `${url.protocol === 'https:' ? 'wss:' : 'ws:'}//${url.host}${url.pathname.replace(/\/$/, '')}/ws/voice`
    }

    return `${protocol}//${window.location.host}${basePath}/ws/voice`
  }, [])

  // Convert Float32 to PCM16
  const float32ToPCM16 = useCallback((float32Array: Float32Array): ArrayBuffer => {
    const pcm16 = new Int16Array(float32Array.length)
    for (let i = 0; i < float32Array.length; i++) {
      const s = Math.max(-1, Math.min(1, float32Array[i]))
      pcm16[i] = s < 0 ? s * 0x8000 : s * 0x7fff
    }
    return pcm16.buffer
  }, [])

  // Convert PCM16 to Float32
  const pcm16ToFloat32 = useCallback((arrayBuffer: ArrayBuffer): Float32Array => {
    const int16Array = new Int16Array(arrayBuffer)
    const float32Array = new Float32Array(int16Array.length)
    for (let i = 0; i < int16Array.length; i++) {
      float32Array[i] = int16Array[i] / 0x8000
    }
    return float32Array
  }, [])

  // Resample audio
  const resample = useCallback(
    (
      audioData: Float32Array,
      fromSampleRate: number,
      toSampleRate: number
    ): Float32Array => {
      if (fromSampleRate === toSampleRate) return audioData

      const ratio = fromSampleRate / toSampleRate
      const newLength = Math.round(audioData.length / ratio)
      const result = new Float32Array(newLength)

      for (let i = 0; i < newLength; i++) {
        const srcIndex = i * ratio
        const srcIndexFloor = Math.floor(srcIndex)
        const srcIndexCeil = Math.min(srcIndexFloor + 1, audioData.length - 1)
        const t = srcIndex - srcIndexFloor
        result[i] =
          audioData[srcIndexFloor] * (1 - t) + audioData[srcIndexCeil] * t
      }

      return result
    },
    []
  )

  // Play audio from queue
  const playAudioQueue = useCallback(async () => {
    if (isPlayingRef.current || audioQueueRef.current.length === 0) return

    isPlayingRef.current = true
    setIsSpeaking(true)

    const audioContext =
      audioContextRef.current || new AudioContext({ sampleRate: SAMPLE_RATE_OUTPUT })
    audioContextRef.current = audioContext

    while (audioQueueRef.current.length > 0) {
      const audioData = audioQueueRef.current.shift()!
      const buffer = audioContext.createBuffer(
        1,
        audioData.length,
        SAMPLE_RATE_OUTPUT
      )
      buffer.getChannelData(0).set(audioData)

      const source = audioContext.createBufferSource()
      source.buffer = buffer
      source.connect(audioContext.destination)
      source.start()

      await new Promise((resolve) => {
        source.onended = resolve
      })
    }

    isPlayingRef.current = false
    setIsSpeaking(false)
  }, [])

  // Handle WebSocket messages
  const handleMessage = useCallback(
    (event: MessageEvent) => {
      try {
        const message: ServerMessage = JSON.parse(event.data)

        switch (message.type) {
          case 'audio':
            if (message.data && typeof message.data === 'string') {
              // Decode base64 audio and add to queue
              const binaryString = atob(message.data)
              const bytes = new Uint8Array(binaryString.length)
              for (let i = 0; i < binaryString.length; i++) {
                bytes[i] = binaryString.charCodeAt(i)
              }
              const float32Data = pcm16ToFloat32(bytes.buffer)
              audioQueueRef.current.push(float32Data)
              playAudioQueue()
            }
            break

          case 'text':
            if (message.data && typeof message.data === 'string') {
              const textData = message.data
              setMessages((prev) => {
                // Check if last message is from assistant and append
                const lastMessage = prev[prev.length - 1]
                if (lastMessage && lastMessage.role === 'assistant') {
                  return [
                    ...prev.slice(0, -1),
                    {
                      ...lastMessage,
                      content: lastMessage.content + textData,
                    },
                  ]
                }
                // Create new assistant message
                return [
                  ...prev,
                  {
                    id: crypto.randomUUID(),
                    role: 'assistant',
                    content: textData,
                    timestamp: new Date(),
                  },
                ]
              })
            }
            break

          case 'status':
            if (message.data === 'connected') {
              setConnectionState('connected')
              setError(null)
            } else if (message.data === 'error') {
              setConnectionState('error')
              setError(message.message || 'Connection error')
            }
            break

          case 'interrupted':
            // Clear audio queue on interruption
            audioQueueRef.current = []
            setIsSpeaking(false)
            break

          case 'tool_call':
            if (message.data && typeof message.data === 'object') {
              const toolCall = message.data as ToolCallResult
              setMessages((prev) => [
                ...prev,
                {
                  id: crypto.randomUUID(),
                  role: 'tool',
                  content: `Called: ${toolCall.function}`,
                  timestamp: new Date(),
                  toolCall: toolCall,
                },
              ])
            }
            break
        }
      } catch (e) {
        console.error('Error parsing message:', e)
      }
    },
    [pcm16ToFloat32, playAudioQueue]
  )

  // Connect to WebSocket
  const connect = useCallback(async () => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return

    setConnectionState('connecting')
    setError(null)

    try {
      const ws = new WebSocket(getWsUrl())
      wsRef.current = ws

      ws.onopen = () => {
        console.log('WebSocket connected')
      }

      ws.onmessage = handleMessage

      ws.onerror = (event) => {
        console.error('WebSocket error:', event)
        setConnectionState('error')
        setError('WebSocket connection failed')
      }

      ws.onclose = () => {
        console.log('WebSocket closed')
        setConnectionState('disconnected')
        setIsListening(false)
      }
    } catch {
      setConnectionState('error')
      setError('Failed to connect')
    }
  }, [getWsUrl, handleMessage])

  // Disconnect from WebSocket
  const disconnect = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close()
      wsRef.current = null
    }
    stopListening()
    setConnectionState('disconnected')
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // Start listening to microphone
  const startListening = useCallback(async () => {
    if (connectionState !== 'connected') {
      await connect()
      // Wait for connection
      await new Promise((resolve) => setTimeout(resolve, 1000))
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          sampleRate: SAMPLE_RATE_INPUT,
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      })

      mediaStreamRef.current = stream

      const audioContext = new AudioContext({ sampleRate: SAMPLE_RATE_INPUT })
      audioContextRef.current = audioContext

      const source = audioContext.createMediaStreamSource(stream)

      // Create analyser for visualization
      const analyser = audioContext.createAnalyser()
      analyser.fftSize = 256
      analyserRef.current = analyser
      source.connect(analyser)

      // Create processor for sending audio
      const processor = audioContext.createScriptProcessor(CHUNK_SIZE, 1, 1)
      processorRef.current = processor

      processor.onaudioprocess = (e) => {
        if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return

        const inputData = e.inputBuffer.getChannelData(0)

        // Resample to 16kHz if needed
        const resampledData = resample(
          inputData,
          audioContext.sampleRate,
          SAMPLE_RATE_INPUT
        )

        // Convert to PCM16
        const pcmData = float32ToPCM16(resampledData)

        // Encode to base64 and send
        const bytes = new Uint8Array(pcmData)
        let binary = ''
        for (let i = 0; i < bytes.length; i++) {
          binary += String.fromCharCode(bytes[i])
        }
        const base64 = btoa(binary)

        wsRef.current.send(JSON.stringify({ type: 'audio', data: base64 }))
      }

      source.connect(processor)
      processor.connect(audioContext.destination)

      // Start audio level visualization
      const updateAudioLevel = () => {
        if (!analyserRef.current) return

        const dataArray = new Uint8Array(analyserRef.current.frequencyBinCount)
        analyserRef.current.getByteFrequencyData(dataArray)

        const average = dataArray.reduce((a, b) => a + b, 0) / dataArray.length
        setAudioLevel(average / 255)

        animationFrameRef.current = requestAnimationFrame(updateAudioLevel)
      }
      updateAudioLevel()

      setIsListening(true)
    } catch (e) {
      console.error('Error starting microphone:', e)
      setError('Failed to access microphone')
    }
  }, [connectionState, connect, float32ToPCM16, resample])

  // Stop listening
  const stopListening = useCallback(() => {
    if (animationFrameRef.current) {
      cancelAnimationFrame(animationFrameRef.current)
      animationFrameRef.current = null
    }

    if (processorRef.current) {
      processorRef.current.disconnect()
      processorRef.current = null
    }

    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((track) => track.stop())
      mediaStreamRef.current = null
    }

    setIsListening(false)
    setAudioLevel(0)
  }, [])

  // Toggle listening
  const toggleListening = useCallback(() => {
    if (isListening) {
      stopListening()
    } else {
      startListening()
    }
  }, [isListening, startListening, stopListening])

  // Send text message
  const sendText = useCallback(
    (text: string) => {
      if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return

      wsRef.current.send(JSON.stringify({ type: 'text', data: text }))

      setMessages((prev) => [
        ...prev,
        {
          id: crypto.randomUUID(),
          role: 'user',
          content: text,
          timestamp: new Date(),
        },
      ])
    },
    []
  )

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      disconnect()
    }
  }, [disconnect])

  return {
    connectionState,
    isListening,
    isSpeaking,
    messages,
    audioLevel,
    error,
    connect,
    disconnect,
    toggleListening,
    sendText,
  }
}

// Animated audio visualizer
function AudioVisualizer({
  level,
  isActive,
  isSpeaking,
}: {
  level: number
  isActive: boolean
  isSpeaking: boolean
}) {
  const bars = 12

  return (
    <div className='flex h-16 items-center justify-center gap-1'>
      {Array.from({ length: bars }).map((_, i) => {
        const delay = i * 0.05
        const baseHeight = 0.2 + Math.random() * 0.3
        const height = isActive
          ? Math.max(0.1, level * (0.5 + Math.random() * 0.5))
          : isSpeaking
            ? baseHeight + Math.sin(Date.now() / 200 + i) * 0.3
            : 0.1

        return (
          <motion.div
            key={i}
            className={cn(
              'w-1.5 rounded-full',
              isActive
                ? 'bg-brand-cornflower'
                : isSpeaking
                  ? 'bg-brand-purple'
                  : 'bg-brand-muted/30'
            )}
            animate={{
              height: `${height * 100}%`,
            }}
            transition={{
              duration: 0.1,
              delay: delay,
            }}
          />
        )
      })}
    </div>
  )
}

// Pulsing orb animation
function PulsingOrb({
  isActive,
  isSpeaking,
}: {
  isActive: boolean
  isSpeaking: boolean
}) {
  return (
    <div className='relative flex h-48 w-48 items-center justify-center'>
      {/* Outer rings */}
      <AnimatePresence>
        {(isActive || isSpeaking) && (
          <>
            <motion.div
              initial={{ scale: 0.8, opacity: 0 }}
              animate={{
                scale: [1, 1.3, 1],
                opacity: [0.3, 0.1, 0.3],
              }}
              exit={{ scale: 0.8, opacity: 0 }}
              transition={{
                duration: 2,
                repeat: Infinity,
                ease: 'easeInOut',
              }}
              className={cn(
                'absolute h-full w-full rounded-full',
                isActive ? 'bg-brand-cornflower/20' : 'bg-brand-purple/20'
              )}
            />
            <motion.div
              initial={{ scale: 0.8, opacity: 0 }}
              animate={{
                scale: [1, 1.2, 1],
                opacity: [0.2, 0.05, 0.2],
              }}
              exit={{ scale: 0.8, opacity: 0 }}
              transition={{
                duration: 2,
                repeat: Infinity,
                ease: 'easeInOut',
                delay: 0.5,
              }}
              className={cn(
                'absolute h-full w-full rounded-full',
                isActive ? 'bg-brand-cornflower/30' : 'bg-brand-purple/30'
              )}
            />
          </>
        )}
      </AnimatePresence>

      {/* Main orb */}
      <motion.div
        animate={{
          scale: isActive ? [1, 1.05, 1] : isSpeaking ? [1, 1.02, 1] : 1,
        }}
        transition={{
          duration: isActive ? 0.3 : 1.5,
          repeat: isActive || isSpeaking ? Infinity : 0,
          ease: 'easeInOut',
        }}
        className={cn(
          'flex h-32 w-32 items-center justify-center rounded-full shadow-xl transition-colors duration-300',
          isActive
            ? 'bg-gradient-to-br from-brand-cornflower to-brand-navy'
            : isSpeaking
              ? 'bg-gradient-to-br from-brand-purple to-brand-navy'
              : 'bg-gradient-to-br from-brand-navy/80 to-brand-navy'
        )}
      >
        <Icons.waves
          className='h-12 w-12 text-white'
          strokeWidth={1.5}
        />
      </motion.div>
    </div>
  )
}

// Tool call result display component
function ToolCallDisplay({ toolCall }: { toolCall: ToolCallResult }) {
  const functionName = toolCall.function
  const result = toolCall.result

  const getFunctionIcon = () => {
    switch (functionName) {
      case 'get_all_tickets':
      case 'search_tickets':
      case 'get_ticket_by_id':
        return <Icons.fileText className='h-4 w-4' />
      case 'create_ticket':
        return <Icons.plus className='h-4 w-4' />
      case 'update_ticket_status':
      case 'assign_ticket':
        return <Icons.edit className='h-4 w-4' />
      case 'get_employees':
        return <Icons.users className='h-4 w-4' />
      case 'get_ticket_summary':
        return <Icons.activity className='h-4 w-4' />
      default:
        return <Icons.zap className='h-4 w-4' />
    }
  }

  const formatFunctionName = (name: string) => {
    return name
      .replace(/_/g, ' ')
      .replace(/\b\w/g, (l) => l.toUpperCase())
  }

  return (
    <div className='space-y-2'>
      <div className='flex items-center gap-2 text-brand-cornflower'>
        {getFunctionIcon()}
        <span className='text-xs font-medium'>
          {formatFunctionName(functionName)}
        </span>
      </div>

      {result.error ? (
        <div className='rounded-lg bg-red-50 p-2 text-xs text-red-600'>
          {result.error}
        </div>
      ) : (
        <div className='space-y-2'>
          {/* Tickets list */}
          {result.tickets && result.tickets.length > 0 && (
            <div className='space-y-1'>
              {result.tickets.slice(0, 5).map((ticket) => (
                <div
                  key={ticket.id}
                  className='rounded-lg border border-brand-cornflower/20 bg-brand-cornflower/5 p-2'
                >
                  <div className='flex items-start justify-between gap-2'>
                    <span className='text-xs font-medium text-brand-navy'>
                      #{ticket.id}: {ticket.title}
                    </span>
                    <span
                      className={cn(
                        'shrink-0 rounded-full px-1.5 py-0.5 text-[10px] font-medium',
                        ticket.priority === 'urgent' &&
                          'bg-red-100 text-red-700',
                        ticket.priority === 'high' &&
                          'bg-orange-100 text-orange-700',
                        ticket.priority === 'medium' &&
                          'bg-yellow-100 text-yellow-700',
                        ticket.priority === 'low' &&
                          'bg-green-100 text-green-700'
                      )}
                    >
                      {ticket.priority}
                    </span>
                  </div>
                  <div className='mt-1 flex items-center gap-2 text-[10px] text-brand-muted'>
                    <span
                      className={cn(
                        'rounded-full px-1.5 py-0.5',
                        ticket.status === 'open' && 'bg-blue-100 text-blue-700',
                        ticket.status === 'in_progress' &&
                          'bg-purple-100 text-purple-700',
                        ticket.status === 'resolved' &&
                          'bg-green-100 text-green-700',
                        ticket.status === 'closed' &&
                          'bg-gray-100 text-gray-700'
                      )}
                    >
                      {ticket.status}
                    </span>
                    {ticket.assignee && <span>→ {ticket.assignee}</span>}
                  </div>
                </div>
              ))}
              {result.tickets.length > 5 && (
                <p className='text-[10px] text-brand-muted'>
                  +{result.tickets.length - 5} more tickets
                </p>
              )}
            </div>
          )}

          {/* Single ticket */}
          {result.ticket && (
            <div className='rounded-lg border border-brand-cornflower/20 bg-brand-cornflower/5 p-2'>
              <div className='flex items-start justify-between gap-2'>
                <span className='text-xs font-medium text-brand-navy'>
                  #{result.ticket.id}: {result.ticket.title}
                </span>
              </div>
              {result.ticket.description && (
                <p className='mt-1 text-[10px] text-brand-muted line-clamp-2'>
                  {result.ticket.description}
                </p>
              )}
              <div className='mt-1 flex items-center gap-2 text-[10px]'>
                <span
                  className={cn(
                    'rounded-full px-1.5 py-0.5',
                    result.ticket.status === 'open' &&
                      'bg-blue-100 text-blue-700',
                    result.ticket.status === 'in_progress' &&
                      'bg-purple-100 text-purple-700'
                  )}
                >
                  {result.ticket.status}
                </span>
                <span
                  className={cn(
                    'rounded-full px-1.5 py-0.5',
                    result.ticket.priority === 'urgent' &&
                      'bg-red-100 text-red-700',
                    result.ticket.priority === 'high' &&
                      'bg-orange-100 text-orange-700'
                  )}
                >
                  {result.ticket.priority}
                </span>
              </div>
            </div>
          )}

          {/* Employees list */}
          {result.employees && result.employees.length > 0 && (
            <div className='grid gap-1'>
              {result.employees.map((emp) => (
                <div
                  key={emp.id}
                  className='flex items-center gap-2 rounded-lg bg-brand-cornflower/5 p-2'
                >
                  <div className='flex h-6 w-6 items-center justify-center rounded-full bg-brand-navy text-[10px] text-white'>
                    {emp.name
                      .split(' ')
                      .map((n) => n[0])
                      .join('')}
                  </div>
                  <div>
                    <p className='text-xs font-medium text-brand-navy'>
                      {emp.name}
                    </p>
                    <p className='text-[10px] text-brand-muted'>
                      {emp.role} • {emp.department}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Summary stats */}
          {result.total_tickets !== undefined && (
            <div className='rounded-lg bg-brand-cornflower/5 p-2'>
              <p className='text-xs font-medium text-brand-navy'>
                Total Tickets: {result.total_tickets}
              </p>
              {result.by_status && (
                <div className='mt-1 flex flex-wrap gap-1'>
                  {Object.entries(result.by_status).map(([status, count]) => (
                    <span
                      key={status}
                      className='rounded-full bg-white px-1.5 py-0.5 text-[10px]'
                    >
                      {status}: {count}
                    </span>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Success message */}
          {result.message && (
            <div className='rounded-lg bg-green-50 p-2 text-xs text-green-700'>
              {result.message}
            </div>
          )}

          {/* Count */}
          {result.count !== undefined && !result.tickets && (
            <p className='text-xs text-brand-muted'>
              Found {result.count} results
            </p>
          )}
        </div>
      )}
    </div>
  )
}

// Message bubble component
function MessageBubble({ message }: { message: Message }) {
  const isUser = message.role === 'user'
  const isTool = message.role === 'tool'

  if (isTool && message.toolCall) {
    return (
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        className='flex justify-start'
      >
        <div className='max-w-[90%] rounded-2xl border border-brand-cornflower/30 bg-gradient-to-br from-brand-cornflower/10 to-white px-4 py-3 shadow-soft'>
          <ToolCallDisplay toolCall={message.toolCall} />
          <p className='mt-2 text-[10px] text-brand-muted'>
            {message.timestamp.toLocaleTimeString([], {
              hour: '2-digit',
              minute: '2-digit',
            })}
          </p>
        </div>
      </motion.div>
    )
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className={cn('flex', isUser ? 'justify-end' : 'justify-start')}
    >
      <div
        className={cn(
          'max-w-[80%] rounded-2xl px-4 py-2',
          isUser
            ? 'bg-brand-navy text-white'
            : 'bg-white/80 text-brand-navy shadow-soft'
        )}
      >
        <p className='text-sm'>{message.content}</p>
        <p
          className={cn(
            'mt-1 text-[10px]',
            isUser ? 'text-white/60' : 'text-brand-muted'
          )}
        >
          {message.timestamp.toLocaleTimeString([], {
            hour: '2-digit',
            minute: '2-digit',
          })}
        </p>
      </div>
    </motion.div>
  )
}

// Main page component
export default function VoiceAssistantPage() {
  const { status } = useSession()
  const {
    connectionState,
    isListening,
    isSpeaking,
    messages,
    audioLevel,
    error,
    connect,
    disconnect,
    toggleListening,
  } = useVoiceAssistant()

  const messagesEndRef = useRef<HTMLDivElement>(null)

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  if (status === 'loading') {
    return (
      <div className='flex h-[80vh] items-center justify-center'>
        <Icons.loader className='h-8 w-8 animate-spin text-brand-cornflower' />
      </div>
    )
  }

  if (status !== 'authenticated') {
    return (
      <div className='flex h-[80vh] flex-col items-center justify-center gap-4'>
        <Icons.micOff className='h-16 w-16 text-brand-muted' />
        <p className='text-lg text-brand-muted'>
          Please sign in to use the Voice Assistant
        </p>
      </div>
    )
  }

  const isConnected = connectionState === 'connected'
  const isConnecting = connectionState === 'connecting'

  return (
    <div className='flex h-[calc(100vh-6rem)] flex-col gap-6'>
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className='flex items-center justify-between'
      >
        <div>
          <h1 className='text-display-4 font-bold tracking-tight text-brand-navy'>
            Voice Assistant
          </h1>
          <p className='text-brand-muted'>
            Real-time conversation powered by Gemini Live API
          </p>
        </div>

        {/* Connection status */}
        <div className='flex items-center gap-3'>
          <div
            className={cn(
              'flex items-center gap-2 rounded-full px-4 py-2 text-sm font-medium transition-all',
              isConnected
                ? 'bg-emerald-100 text-emerald-700'
                : isConnecting
                  ? 'bg-amber-100 text-amber-700'
                  : error
                    ? 'bg-red-100 text-red-700'
                    : 'bg-gray-100 text-gray-600'
            )}
          >
            <span
              className={cn(
                'h-2 w-2 rounded-full',
                isConnected
                  ? 'bg-emerald-500'
                  : isConnecting
                    ? 'animate-pulse bg-amber-500'
                    : error
                      ? 'bg-red-500'
                      : 'bg-gray-400'
              )}
            />
            {isConnected
              ? 'Connected'
              : isConnecting
                ? 'Connecting...'
                : error
                  ? 'Error'
                  : 'Disconnected'}
          </div>

          <Button
            variant={isConnected ? 'outline' : 'gradient'}
            size='sm'
            onClick={isConnected ? disconnect : connect}
            disabled={isConnecting}
          >
            {isConnected ? (
              <>
                <Icons.phoneOff className='mr-2 h-4 w-4' />
                Disconnect
              </>
            ) : (
              <>
                <Icons.phone className='mr-2 h-4 w-4' />
                Connect
              </>
            )}
          </Button>
        </div>
      </motion.div>

      {/* Main content */}
      <div className='grid flex-1 gap-6 lg:grid-cols-2'>
        {/* Voice interface */}
        <Card className='relative flex flex-col items-center justify-center overflow-hidden'>
          <CardWatermark opacity={3} scale={1.2} />

          <CardContent className='relative z-10 flex flex-col items-center justify-center gap-8 py-12'>
            {/* Pulsing orb */}
            <PulsingOrb isActive={isListening} isSpeaking={isSpeaking} />

            {/* Audio visualizer */}
            <AudioVisualizer
              level={audioLevel}
              isActive={isListening}
              isSpeaking={isSpeaking}
            />

            {/* Status text */}
            <AnimatePresence mode='wait'>
              <motion.p
                key={isListening ? 'listening' : isSpeaking ? 'speaking' : 'idle'}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                className='text-center text-lg font-medium text-brand-muted'
              >
                {isListening
                  ? 'Listening...'
                  : isSpeaking
                    ? 'Speaking...'
                    : isConnected
                      ? 'Tap to start speaking'
                      : 'Connect to start'}
              </motion.p>
            </AnimatePresence>

            {/* Microphone button */}
            <motion.div whileHover={{ scale: 1.05 }} whileTap={{ scale: 0.95 }}>
              <Button
                size='lg'
                variant={isListening ? 'destructive' : 'gradient'}
                className={cn(
                  'h-16 w-16 rounded-full p-0',
                  isListening && 'animate-pulse'
                )}
                onClick={toggleListening}
                disabled={!isConnected}
              >
                {isListening ? (
                  <Icons.micOff className='h-7 w-7' />
                ) : (
                  <Icons.mic className='h-7 w-7' />
                )}
              </Button>
            </motion.div>

            {/* Error display */}
            {error && (
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className='flex items-center gap-2 rounded-lg bg-red-100 px-4 py-2 text-sm text-red-700'
              >
                <Icons.alertCircle className='h-4 w-4' />
                {error}
              </motion.div>
            )}
          </CardContent>
        </Card>

        {/* Conversation transcript */}
        <Card className='relative flex flex-col overflow-hidden'>
          <CardWatermark opacity={2} scale={0.8} />

          <div className='border-b border-black/[0.04] px-6 py-4'>
            <h2 className='flex items-center gap-2 text-lg font-semibold text-brand-navy'>
              <Icons.fileText className='h-5 w-5 text-brand-cornflower' />
              Conversation
            </h2>
          </div>

          <CardContent className='scrollbar-thin scrollbar-thumb-brand-muted/20 relative z-10 flex-1 overflow-y-auto p-6'>
            {messages.length === 0 ? (
              <div className='flex h-full flex-col items-center justify-center gap-4 text-center'>
                <div className='rounded-2xl bg-brand-cornflower/10 p-4'>
                  <Icons.sparkles className='h-8 w-8 text-brand-cornflower' />
                </div>
                <div>
                  <p className='font-medium text-brand-navy'>No messages yet</p>
                  <p className='mt-1 text-sm text-brand-muted'>
                    Start speaking to begin a conversation
                  </p>
                </div>
              </div>
            ) : (
              <div className='space-y-4'>
                {messages.map((message) => (
                  <MessageBubble key={message.id} message={message} />
                ))}
                <div ref={messagesEndRef} />
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Tips */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.5 }}
        className='flex items-center justify-center gap-6 text-sm text-brand-muted'
      >
        <span className='flex items-center gap-2'>
          <Icons.info className='h-4 w-4' />
          Use headphones for best experience
        </span>
        <span className='hidden sm:flex sm:items-center sm:gap-2'>
          <Icons.mic className='h-4 w-4' />
          Speak naturally to interrupt
        </span>
      </motion.div>
    </div>
  )
}
