import { useState, useEffect, useRef } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';

interface TutorialSession {
  id: string;
  courseId: string;
  courseName: string;
  status: 'connecting' | 'active' | 'ended';
  avatarVideoUrl?: string;
  roomName?: string;
}

export default function TutorialPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const courseId = searchParams.get('courseId');
  const chapterId = searchParams.get('chapterId');
  
  const [session, setSession] = useState<TutorialSession | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isMuted, setIsMuted] = useState(false);
  const [isVideoEnabled, setIsVideoEnabled] = useState(true);
  const videoRef = useRef<HTMLVideoElement>(null);

  useEffect(() => {
    if (!courseId || !chapterId) {
      navigate('/sessions');
      return;
    }

    startTutorialSession();
  }, [courseId, chapterId]);

  const startTutorialSession = async () => {
    try {
      // For now, use mock data since backend might not be running
      // Simulate API delay
      await new Promise(resolve => setTimeout(resolve, 1000));
      
      // Mock session data
      const mockSession = {
        id: `session-${Date.now()}`,
        courseId: courseId || '',
        courseName: `Chapter ${chapterId} - Tutorial Session`,
        status: 'active' as const,
        avatarVideoUrl: undefined, // Will show placeholder avatar
        roomName: `room-${courseId}-${chapterId}`
      };
      
      setSession(mockSession);
      setIsLoading(false);
      
      /* Real API call (commented out for mock mode)
      const response = await fetch(`${import.meta.env.VITE_API_URL}/api/v1/ai/start-tutoring`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({ courseId, chapterId })
      });

      if (response.ok) {
        const data = await response.json();
        setSession({
          id: data.sessionId,
          courseId: courseId || '',
          courseName: data.courseName || 'Tutorial Session',
          status: 'active',
          avatarVideoUrl: data.avatarVideoUrl,
          roomName: data.roomName
        });
      } else {
        alert('Failed to start tutorial session');
        navigate('/sessions');
      }
      */
    } catch (error) {
      console.error('Error starting tutorial:', error);
      alert('Error starting tutorial session');
      navigate('/sessions');
    } finally {
      setIsLoading(false);
    }
  };

  const endSession = async () => {
    if (!session) return;

    try {
      // Mock mode - just end the session
      setSession({ ...session, status: 'ended' });
      setTimeout(() => navigate('/sessions'), 2000);
      
      /* Real API call (commented out for mock mode)
      await fetch(`${import.meta.env.VITE_API_URL}/api/v1/ai/end-tutoring`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({ sessionId: session.id })
      });

      setSession({ ...session, status: 'ended' });
      setTimeout(() => navigate('/sessions'), 2000);
      */
    } catch (error) {
      console.error('Error ending session:', error);
    }
  };

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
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
    <div className="min-h-screen bg-gray-50 flex flex-col">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-xl font-bold text-white">{session.courseName}</h1>
            <p className="text-sm text-gray-400">Interactive AI Tutoring Session</p>
          </div>
          <div className="flex items-center gap-4">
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
      </div>

      {/* Main Content */}
      <div className="flex-1 flex">
        {/* Left: Avatar Video Section (40%) */}
        <div className="w-2/5 bg-black relative border-r border-gray-700">
          {session.avatarVideoUrl ? (
            <video
              ref={videoRef}
              src={session.avatarVideoUrl}
              autoPlay
              loop
              className="w-full h-full object-contain"
            />
          ) : (
            <div className="w-full h-full flex items-center justify-center">
              <div className="text-center">
                <div className="w-32 h-32 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-full mx-auto mb-4 flex items-center justify-center">
                  <svg className="w-16 h-16 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
                  </svg>
                </div>
                <p className="text-white text-lg font-medium">AI Tutor Avatar</p>
                <p className="text-gray-400 text-sm mt-2">Photorealistic avatar with cloned voice</p>
              </div>
            </div>
          )}

          {/* Video Controls Overlay */}
          <div className="absolute bottom-6 left-1/2 transform -translate-x-1/2 flex gap-4">
            <button
              onClick={() => setIsMuted(!isMuted)}
              className="p-4 bg-white hover:bg-gray-100 rounded-full transition-colors border border-gray-200"
              title={isMuted ? 'Unmute' : 'Mute'}
            >
              {isMuted ? (
                <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z" />
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2" />
                </svg>
              ) : (
                <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15.536 8.464a5 5 0 010 7.072m2.828-9.9a9 9 0 010 12.728M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z" />
                </svg>
              )}
            </button>

            <button
              onClick={() => setIsVideoEnabled(!isVideoEnabled)}
              className="p-4 bg-white hover:bg-gray-100 rounded-full transition-colors border border-gray-200"
              title={isVideoEnabled ? 'Disable Video' : 'Enable Video'}
            >
              {isVideoEnabled ? (
                <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
                </svg>
              ) : (
                <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M18.364 18.364A9 9 0 005.636 5.636m12.728 12.728A9 9 0 015.636 5.636m12.728 12.728L5.636 5.636" />
                </svg>
              )}
            </button>
          </div>
        </div>

        {/* Right: Course Content Section (60%) */}
        <div className="w-3/5 bg-white flex flex-col border-l border-gray-200">
          <div className="p-4 border-b border-gray-200">
            <h2 className="text-lg font-semibold text-gray-900">Course Content</h2>
            <p className="text-sm text-gray-400">AI-generated lesson with synchronized narration</p>
          </div>

          <div className="flex-1 overflow-y-auto p-6 space-y-6">
            {/* Course Content */}
            <div className="bg-gray-50 rounded-lg p-6 border border-gray-200">
              <h3 className="text-xl font-bold text-gray-900 mb-4">Chapter Overview</h3>
              <p className="text-gray-700 leading-relaxed mb-4">
                Welcome to this chapter! In this lesson, we'll explore the fundamental concepts 
                and build a strong foundation for your understanding.
              </p>
              
              <div className="space-y-4 mt-6">
                <div className="bg-white rounded-lg p-4 border-l-4 border-indigo-500">
                  <h4 className="text-lg font-semibold text-gray-900 mb-2">Learning Objectives</h4>
                  <ul className="list-disc list-inside text-gray-700 space-y-2">
                    <li>Understand the core concepts and principles</li>
                    <li>Apply knowledge through practical examples</li>
                    <li>Develop problem-solving skills</li>
                    <li>Master key techniques and methods</li>
                  </ul>
                </div>

                <div className="bg-white rounded-lg p-4 border-l-4 border-purple-500">
                  <h4 className="text-lg font-semibold text-gray-900 mb-2">Key Concepts</h4>
                  <div className="text-gray-700 space-y-3">
                    <p>
                      <span className="font-semibold text-indigo-400">Concept 1:</span> Introduction to the fundamental 
                      principles that form the basis of this topic.
                    </p>
                    <p>
                      <span className="font-semibold text-indigo-400">Concept 2:</span> Building upon the basics with 
                      more advanced techniques and applications.
                    </p>
                    <p>
                      <span className="font-semibold text-indigo-400">Concept 3:</span> Practical examples and 
                      real-world scenarios to reinforce learning.
                    </p>
                  </div>
                </div>

                <div className="bg-white rounded-lg p-4 border-l-4 border-green-500">
                  <h4 className="text-lg font-semibold text-gray-900 mb-2">Practice Examples</h4>
                  <div className="space-y-3">
                    <div className="bg-gray-50 rounded p-3">
                      <p className="text-sm font-mono text-green-600 mb-2">Example 1:</p>
                      <p className="text-gray-700">Step-by-step walkthrough of a sample problem...</p>
                    </div>
                    <div className="bg-gray-50 rounded p-3">
                      <p className="text-sm font-mono text-green-600 mb-2">Example 2:</p>
                      <p className="text-gray-700">Another practical application to solidify understanding...</p>
                    </div>
                  </div>
                </div>

                <div className="bg-indigo-900/30 border border-indigo-500/50 rounded-lg p-4">
                  <div className="flex items-start gap-3">
                    <svg className="w-6 h-6 text-indigo-400 flex-shrink-0 mt-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    <div>
                      <h4 className="text-white font-semibold mb-1">Pro Tip</h4>
                      <p className="text-sm text-gray-300">
                        The AI tutor on the left is narrating this content with a cloned voice. 
                        You can pause, rewind, or ask questions at any time!
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* Additional Content Sections */}
            <div className="bg-gray-50 rounded-lg p-6 border border-gray-200">
              <h3 className="text-xl font-bold text-gray-900 mb-4">Summary & Next Steps</h3>
              <p className="text-gray-700 leading-relaxed mb-4">
                Great job completing this lesson! You've learned the essential concepts and 
                practiced with real examples.
              </p>
              <div className="flex gap-3 mt-4">
                <button className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg transition-colors">
                  Mark as Complete
                </button>
                <button className="px-4 py-2 bg-gray-700 hover:bg-gray-600 text-white rounded-lg transition-colors">
                  Take Quiz
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Features Info Bar */}
      <div className="bg-white border-t border-gray-200 px-6 py-3">
        <div className="flex items-center justify-between text-sm">
          <div className="flex items-center gap-6 text-gray-600">
            <span>🎭 Photorealistic Avatar</span>
            <span>🗣️ Voice Interaction</span>
            <span>🧠 AI-Powered Tutoring</span>
            <span>📊 Real-time Progress Tracking</span>
          </div>
          <div className="text-gray-400">
            Session ID: {session.id.substring(0, 8)}...
          </div>
        </div>
      </div>
    </div>
  );
}
