import { useState, useEffect, useRef } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import {
  Video,
  FileText,
  HelpCircle,
  Sparkles,
  Mic,
  MicOff,
  VideoOff,
  Send,
  X,
  Maximize2,
  Minimize2,
  Monitor,
  MessageSquare,
  CheckCircle,
  Clock,
  ArrowLeft
} from 'lucide-react';

type ActivityMode = 'video' | 'worksheet' | 'doubt' | 'interactive';

interface Message {
  id: string;
  sender: 'student' | 'tutor';
  content: string;
  timestamp: Date;
}

interface TutoringSession {
  id: string;
  courseId: string;
  chapterId: string;
  courseName: string;
  chapterName: string;
  status: 'connecting' | 'active' | 'ended';
  avatarVideoUrl?: string;
  startTime: Date;
  duration: number;
}

export default function InteractiveTutoringPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const courseId = searchParams.get('courseId');
  const chapterId = searchParams.get('chapterId');

  const [session, setSession] = useState<TutoringSession | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [activityMode, setActivityMode] = useState<ActivityMode>('video');
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isMuted, setIsMuted] = useState(false);
  const [isVideoEnabled, setIsVideoEnabled] = useState(true);
  const [isPipMode, setIsPipMode] = useState(false);
  const [isScreenSharing, setIsScreenSharing] = useState(false);
  const [sessionDuration, setSessionDuration] = useState(0);

  const videoRef = useRef<HTMLVideoElement>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!courseId || !chapterId) {
      navigate('/sessions');
      return;
    }

    startTutoringSession();
  }, [courseId, chapterId]);

  useEffect(() => {
    if (session?.status === 'active') {
      const timer = setInterval(() => {
        setSessionDuration(prev => prev + 1);
      }, 1000);
      return () => clearInterval(timer);
    }
  }, [session?.status]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const startTutoringSession = async () => {
    try {
      // Mock mode - simulate API delay
      await new Promise(resolve => setTimeout(resolve, 1000));
      
      // Mock session data
      const mockSession: TutoringSession = {
        id: `session-${Date.now()}`,
        courseId: courseId || '',
        chapterId: chapterId || '',
        courseName: 'Mathematics - 5th Grade',
        chapterName: `Chapter ${chapterId} - Multiplying Fractions`,
        status: 'active',
        avatarVideoUrl: undefined,
        startTime: new Date(),
        duration: 0
      };
      
      setSession(mockSession);
      
      // Add welcome message
      setMessages([{
        id: '1',
        sender: 'tutor',
        content: `Hello! I'm your AI tutor. I'm excited to help you learn ${mockSession.chapterName}. Let's get started!`,
        timestamp: new Date()
      }]);
      
      setIsLoading(false);
      
      /* Real API call (commented out for mock mode)
      const response = await fetch(`${import.meta.env.VITE_API_URL}/api/v1/tutoring/start`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({ courseId, chapterId })
      });

      if (response.ok) {
        const data = await response.json();
        const newSession: TutoringSession = {
          id: data.sessionId,
          courseId: courseId || '',
          chapterId: chapterId || '',
          courseName: data.courseName || 'Course',
          chapterName: data.chapterName || 'Chapter',
          status: 'active',
          avatarVideoUrl: data.avatarVideoUrl,
          startTime: new Date(),
          duration: 0
        };
        setSession(newSession);

        // Add welcome message
        setMessages([{
          id: '1',
          sender: 'tutor',
          content: `Hello! I'm your AI tutor. I'm excited to help you learn ${data.chapterName}. Let's get started!`,
          timestamp: new Date()
        }]);
      } else {
        alert('Failed to start tutoring session');
        navigate('/sessions');
      }
      */
    } catch (error) {
      console.error('Error starting tutoring:', error);
      alert('Error starting tutoring session');
      navigate('/sessions');
    }
  };

  const endSession = async () => {
    if (!session) return;

    if (!confirm('Are you sure you want to end this tutoring session?')) {
      return;
    }

    try {
      await fetch(`${import.meta.env.VITE_API_URL}/api/v1/tutoring/end`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({ sessionId: session.id })
      });

      setSession({ ...session, status: 'ended' });
      setTimeout(() => navigate('/sessions'), 2000);
    } catch (error) {
      console.error('Error ending session:', error);
    }
  };

  const sendMessage = async () => {
    if (!inputMessage.trim() || !session) return;

    const newMessage: Message = {
      id: Date.now().toString(),
      sender: 'student',
      content: inputMessage,
      timestamp: new Date()
    };

    setMessages(prev => [...prev, newMessage]);
    setInputMessage('');

    // Simulate AI response
    setTimeout(() => {
      const aiResponse: Message = {
        id: (Date.now() + 1).toString(),
        sender: 'tutor',
        content: 'I understand your question. Let me explain that concept in detail...',
        timestamp: new Date()
      };
      setMessages(prev => [...prev, aiResponse]);
    }, 1000);
  };

  const toggleScreenSharing = async () => {
    if (!isScreenSharing) {
      try {
        // Request screen sharing permission
        const stream = await navigator.mediaDevices.getDisplayMedia({ video: true });
        setIsScreenSharing(true);
        
        // Add message about screen sharing
        const message: Message = {
          id: Date.now().toString(),
          sender: 'tutor',
          content: 'Great! I can now see your screen. Feel free to show me your work and I\'ll provide guidance.',
          timestamp: new Date()
        };
        setMessages(prev => [...prev, message]);

        // Stop sharing when user stops
        stream.getVideoTracks()[0].onended = () => {
          setIsScreenSharing(false);
        };
      } catch (error) {
        console.error('Error sharing screen:', error);
        alert('Unable to share screen. Please check your browser permissions.');
      }
    } else {
      setIsScreenSharing(false);
    }
  };

  const formatDuration = (seconds: number): string => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-900">
        <div className="text-center">
          <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-indigo-500 mx-auto mb-4"></div>
          <p className="text-xl text-gray-300">Connecting to AI Tutor...</p>
          <p className="text-sm text-gray-400 mt-2">Preparing your personalized learning session</p>
        </div>
      </div>
    );
  }

  if (!session) {
    return null;
  }

  return (
    <div className="min-h-screen bg-gray-900 flex flex-col">
      {/* Header */}
      <div className="bg-gray-800 border-b border-gray-700 px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <button
              onClick={() => navigate('/sessions')}
              className="p-2 hover:bg-gray-700 rounded-lg transition-colors"
              title="Back to sessions"
            >
              <ArrowLeft className="h-5 w-5 text-gray-400" />
            </button>
            <div>
              <h1 className="text-xl font-bold text-white">{session.courseName}</h1>
              <p className="text-sm text-gray-400">{session.chapterName}</p>
            </div>
          </div>
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2 text-gray-400">
              <Clock className="h-4 w-4" />
              <span className="text-sm font-mono">{formatDuration(sessionDuration)}</span>
            </div>
            <span className={`px-3 py-1 rounded-full text-sm font-medium ${
              session.status === 'active' 
                ? 'bg-green-900/50 text-green-300 border border-green-500/50' 
                : 'bg-gray-700 text-gray-300'
            }`}>
              {session.status === 'active' ? '● Live' : 'Ended'}
            </span>
            <button
              onClick={endSession}
              className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg font-medium transition-colors"
            >
              End Session
            </button>
          </div>
        </div>

        {/* Activity Mode Selector */}
        <div className="mt-4 flex gap-2">
          <button
            onClick={() => setActivityMode('video')}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-all ${
              activityMode === 'video'
                ? 'bg-indigo-600 text-white'
                : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
            }`}
          >
            <Video className="h-4 w-4" />
            Video Lesson
          </button>
          <button
            onClick={() => setActivityMode('worksheet')}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-all ${
              activityMode === 'worksheet'
                ? 'bg-indigo-600 text-white'
                : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
            }`}
          >
            <FileText className="h-4 w-4" />
            Worksheet
          </button>
          <button
            onClick={() => setActivityMode('doubt')}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-all ${
              activityMode === 'doubt'
                ? 'bg-indigo-600 text-white'
                : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
            }`}
          >
            <HelpCircle className="h-4 w-4" />
            Doubt Clearance
          </button>
          <button
            onClick={() => setActivityMode('interactive')}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-all ${
              activityMode === 'interactive'
                ? 'bg-indigo-600 text-white'
                : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
            }`}
          >
            <Sparkles className="h-4 w-4" />
            Interactive Activity
          </button>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex overflow-hidden">
        {/* Main Activity Area */}
        <div className="flex-1 bg-black relative flex flex-col">
          {activityMode === 'video' ? (
            // Full Video Mode
            <div className="flex-1 relative">
              {session.avatarVideoUrl ? (
                <video
                  ref={videoRef}
                  src={session.avatarVideoUrl}
                  autoPlay
                  loop
                  muted={isMuted}
                  className="w-full h-full object-contain"
                />
              ) : (
                <div className="w-full h-full flex items-center justify-center">
                  <div className="text-center">
                    <div className="w-32 h-32 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-full mx-auto mb-4 flex items-center justify-center">
                      <Video className="w-16 h-16 text-white" />
                    </div>
                    <p className="text-white text-lg font-medium">AI Tutor Avatar</p>
                    <p className="text-gray-400 text-sm mt-2">Loading avatar video...</p>
                  </div>
                </div>
              )}

              {/* Video Controls */}
              <div className="absolute bottom-6 left-1/2 transform -translate-x-1/2 flex gap-4">
                <button
                  onClick={() => setIsMuted(!isMuted)}
                  className="p-4 bg-gray-800/90 hover:bg-gray-700 rounded-full transition-colors"
                  title={isMuted ? 'Unmute' : 'Mute'}
                >
                  {isMuted ? <MicOff className="w-6 h-6 text-white" /> : <Mic className="w-6 h-6 text-white" />}
                </button>
                <button
                  onClick={() => setIsVideoEnabled(!isVideoEnabled)}
                  className="p-4 bg-gray-800/90 hover:bg-gray-700 rounded-full transition-colors"
                  title={isVideoEnabled ? 'Disable Video' : 'Enable Video'}
                >
                  {isVideoEnabled ? <Video className="w-6 h-6 text-white" /> : <VideoOff className="w-6 h-6 text-white" />}
                </button>
              </div>
            </div>
          ) : (
            // Other Modes with PiP Avatar
            <div className="flex-1 bg-gray-900 p-6 relative">
              {/* Picture-in-Picture Avatar */}
              {!isPipMode && (
                <div className="absolute top-6 right-6 w-64 h-48 bg-black rounded-lg overflow-hidden shadow-2xl border-2 border-indigo-500 z-10">
                  {session.avatarVideoUrl ? (
                    <video
                      src={session.avatarVideoUrl}
                      autoPlay
                      loop
                      muted={isMuted}
                      className="w-full h-full object-cover"
                    />
                  ) : (
                    <div className="w-full h-full flex items-center justify-center bg-gradient-to-br from-indigo-500 to-purple-600">
                      <Video className="w-12 h-12 text-white" />
                    </div>
                  )}
                  <button
                    onClick={() => setIsPipMode(true)}
                    className="absolute top-2 right-2 p-1 bg-gray-800/90 hover:bg-gray-700 rounded transition-colors"
                    title="Minimize"
                  >
                    <Minimize2 className="w-4 h-4 text-white" />
                  </button>
                </div>
              )}

              {isPipMode && (
                <button
                  onClick={() => setIsPipMode(false)}
                  className="absolute top-6 right-6 p-3 bg-indigo-600 hover:bg-indigo-700 rounded-full shadow-lg z-10"
                  title="Show Avatar"
                >
                  <Maximize2 className="w-5 h-5 text-white" />
                </button>
              )}

              {/* Activity Content */}
              <div className="max-w-4xl mx-auto">
                {activityMode === 'worksheet' && (
                  <div className="bg-gray-800 rounded-lg p-8 border border-gray-700">
                    <h2 className="text-2xl font-bold text-white mb-4">Practice Worksheet</h2>
                    <p className="text-gray-300 mb-6">
                      Complete the following exercises. Your AI tutor is watching and will provide guidance if needed.
                    </p>
                    <div className="space-y-6">
                      <div className="bg-gray-900 rounded-lg p-6">
                        <h3 className="text-lg font-semibold text-white mb-3">Question 1</h3>
                        <p className="text-gray-300 mb-4">Solve the following problem:</p>
                        <textarea
                          className="w-full h-32 px-4 py-3 bg-gray-800 border border-gray-600 rounded-lg text-white placeholder-gray-400 focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                          placeholder="Type your answer here..."
                        />
                      </div>
                      <div className="bg-gray-900 rounded-lg p-6">
                        <h3 className="text-lg font-semibold text-white mb-3">Question 2</h3>
                        <p className="text-gray-300 mb-4">Explain your reasoning:</p>
                        <textarea
                          className="w-full h-32 px-4 py-3 bg-gray-800 border border-gray-600 rounded-lg text-white placeholder-gray-400 focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                          placeholder="Type your answer here..."
                        />
                      </div>
                    </div>
                  </div>
                )}

                {activityMode === 'doubt' && (
                  <div className="bg-gray-800 rounded-lg p-8 border border-gray-700">
                    <h2 className="text-2xl font-bold text-white mb-4">Doubt Clearance</h2>
                    <p className="text-gray-300 mb-6">
                      Ask any questions you have about the chapter. Your AI tutor will provide detailed explanations.
                    </p>
                    <div className="bg-gray-900 rounded-lg p-6">
                      <button
                        onClick={toggleScreenSharing}
                        className={`w-full flex items-center justify-center gap-3 px-6 py-4 rounded-lg font-medium transition-all ${
                          isScreenSharing
                            ? 'bg-green-600 hover:bg-green-700 text-white'
                            : 'bg-indigo-600 hover:bg-indigo-700 text-white'
                        }`}
                      >
                        <Monitor className="h-5 w-5" />
                        {isScreenSharing ? 'Stop Sharing Screen' : 'Share Your Screen'}
                      </button>
                      {isScreenSharing && (
                        <div className="mt-4 p-4 bg-green-900/20 border border-green-500/50 rounded-lg">
                          <div className="flex items-center gap-2 text-green-400">
                            <CheckCircle className="h-5 w-5" />
                            <span className="font-medium">Screen sharing active</span>
                          </div>
                          <p className="text-sm text-gray-300 mt-2">
                            Your AI tutor can now see your screen and provide real-time guidance on your work.
                          </p>
                        </div>
                      )}
                    </div>
                  </div>
                )}

                {activityMode === 'interactive' && (
                  <div className="bg-gray-800 rounded-lg p-8 border border-gray-700">
                    <h2 className="text-2xl font-bold text-white mb-4">Interactive Activity</h2>
                    <p className="text-gray-300 mb-6">
                      Engage with interactive exercises designed to reinforce your learning.
                    </p>
                    <div className="grid grid-cols-2 gap-4">
                      <div className="bg-gray-900 rounded-lg p-6 text-center hover:bg-gray-800 transition-colors cursor-pointer">
                        <Sparkles className="h-12 w-12 text-indigo-400 mx-auto mb-3" />
                        <h3 className="text-white font-semibold mb-2">Quiz Mode</h3>
                        <p className="text-sm text-gray-400">Test your knowledge</p>
                      </div>
                      <div className="bg-gray-900 rounded-lg p-6 text-center hover:bg-gray-800 transition-colors cursor-pointer">
                        <FileText className="h-12 w-12 text-purple-400 mx-auto mb-3" />
                        <h3 className="text-white font-semibold mb-2">Practice Problems</h3>
                        <p className="text-sm text-gray-400">Solve exercises</p>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Chat Panel */}
        <div className="w-96 bg-gray-800 border-l border-gray-700 flex flex-col">
          <div className="p-4 border-b border-gray-700">
            <div className="flex items-center gap-2">
              <MessageSquare className="h-5 w-5 text-indigo-400" />
              <h2 className="text-lg font-semibold text-white">Chat with AI Tutor</h2>
            </div>
            <p className="text-sm text-gray-400 mt-1">Ask questions anytime</p>
          </div>

          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {messages.map((message) => (
              <div
                key={message.id}
                className={`rounded-lg p-3 ${
                  message.sender === 'tutor'
                    ? 'bg-indigo-900/30 border border-indigo-500/50'
                    : 'bg-gray-700'
                }`}
              >
                <p className={`text-sm font-medium mb-1 ${
                  message.sender === 'tutor' ? 'text-indigo-300' : 'text-gray-400'
                }`}>
                  {message.sender === 'tutor' ? 'AI Tutor' : 'You'}
                </p>
                <p className="text-sm text-gray-300">{message.content}</p>
                <p className="text-xs text-gray-500 mt-1">
                  {message.timestamp.toLocaleTimeString()}
                </p>
              </div>
            ))}
            <div ref={messagesEndRef} />
          </div>

          {/* Input Area */}
          <div className="p-4 border-t border-gray-700">
            <div className="flex gap-2">
              <input
                type="text"
                value={inputMessage}
                onChange={(e) => setInputMessage(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && sendMessage()}
                placeholder="Type your question..."
                className="flex-1 px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white placeholder-gray-400 focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
              />
              <button
                onClick={sendMessage}
                disabled={!inputMessage.trim()}
                className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 disabled:bg-gray-700 disabled:cursor-not-allowed text-white rounded-lg transition-colors"
              >
                <Send className="w-5 h-5" />
              </button>
            </div>
            <p className="text-xs text-gray-400 mt-2">
              💡 Tip: You can also use voice commands to interact
            </p>
          </div>
        </div>
      </div>

      {/* Features Info Bar */}
      <div className="bg-gray-800 border-t border-gray-700 px-6 py-3">
        <div className="flex items-center justify-between text-sm">
          <div className="flex items-center gap-6 text-gray-400">
            <span>🎭 AI Avatar</span>
            <span>🗣️ Voice Interaction</span>
            <span>📊 Screen Sharing</span>
            <span>💬 Real-time Chat</span>
          </div>
          <div className="text-gray-400">
            Session ID: {session.id.substring(0, 8)}...
          </div>
        </div>
      </div>
    </div>
  );
}
