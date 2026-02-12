import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Loader2, Sparkles, AlertCircle, CheckCircle, DollarSign } from 'lucide-react';
import { toast } from '../components/Toast';

interface CourseFormData {
  title: string;
  subject: string;
  gradeLevel: number;
  learningObjectives: string;
  duration: number;
  curriculum: string;
}

export default function CourseCreationPage() {
  const navigate = useNavigate();
  const [isGenerating, setIsGenerating] = useState(false);
  const [workflowId, setWorkflowId] = useState<string | null>(null);
  const [progress, setProgress] = useState(0);
  const [currentStep, setCurrentStep] = useState('');
  const [estimatedCost, setEstimatedCost] = useState<number | null>(null);
  const [showCostEstimate, setShowCostEstimate] = useState(false);
  
  const [formData, setFormData] = useState<CourseFormData>({
    title: '',
    subject: '',
    gradeLevel: 5,
    learningObjectives: '',
    duration: 4,
    curriculum: 'Common Core'
  });

  // Estimate cost before generation
  const handleEstimateCost = async () => {
    const apiUrl = import.meta.env.VITE_API_URL || import.meta.env.VITE_BACKEND_URL || 'http://localhost:8000';
    
    try {
      const response = await fetch(`${apiUrl}/api/v1/ai/estimate-cost`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({
          workflow: 'course_generate',
          params: formData
        })
      });

      if (response.ok) {
        const result = await response.json();
        setEstimatedCost(result.estimated_credits);
        setShowCostEstimate(true);
      } else {
        const error = await response.json();
        toast.error(error.detail || 'Failed to estimate cost');
      }
    } catch (error) {
      console.error('Error estimating cost:', error);
      toast.error('Network error. Please check your connection.');
    }
  };

  // Poll workflow status
  const pollWorkflowStatus = async (id: string) => {
    const apiUrl = import.meta.env.VITE_API_URL || import.meta.env.VITE_BACKEND_URL || 'http://localhost:8000';
    let pollAttempts = 0;
    const maxAttempts = 150; // 5 minutes max (150 * 2 seconds)
    
    const pollInterval = setInterval(async () => {
      pollAttempts++;
      
      // Timeout after max attempts
      if (pollAttempts >= maxAttempts) {
        clearInterval(pollInterval);
        setIsGenerating(false);
        toast.error('Course generation timed out. Please try again.');
        return;
      }
      
      try {
        const response = await fetch(
          `${apiUrl}/api/v1/ai/workflow-status/${id}`,
          {
            headers: {
              'Authorization': `Bearer ${localStorage.getItem('token')}`
            }
          }
        );

        if (response.ok) {
          const status = await response.json();
          setProgress(status.progress || 0);
          setCurrentStep(status.current_step || 'Processing...');

          if (status.status === 'completed') {
            clearInterval(pollInterval);
            setIsGenerating(false);
            toast.success('Course generated successfully!');
            navigate('/dashboard');
          } else if (status.status === 'failed') {
            clearInterval(pollInterval);
            setIsGenerating(false);
            toast.error(status.error || 'Course generation failed');
          }
        } else if (response.status === 404) {
          // Workflow not found yet, keep polling
          console.log('Workflow not found yet, continuing to poll...');
        } else {
          clearInterval(pollInterval);
          setIsGenerating(false);
          toast.error('Failed to check workflow status');
        }
      } catch (error) {
        console.error('Error polling status:', error);
        // Don't stop polling on network errors, just log them
      }
    }, 2000);

    // Cleanup on unmount
    return () => clearInterval(pollInterval);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    // Validate form
    if (!formData.title || !formData.subject || !formData.learningObjectives) {
      toast.warning('Please fill in all required fields');
      return;
    }

    // Show cost estimate if not already shown
    if (!showCostEstimate) {
      await handleEstimateCost();
      return;
    }

    const apiUrl = import.meta.env.VITE_API_URL || import.meta.env.VITE_BACKEND_URL || 'http://localhost:8000';
    
    setIsGenerating(true);
    setProgress(0);
    setCurrentStep('Initializing...');

    try {
      const response = await fetch(`${apiUrl}/api/v1/ai/generate-course`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify(formData)
      });

      if (response.ok) {
        const result = await response.json();
        setWorkflowId(result.workflow_id);
        pollWorkflowStatus(result.workflow_id);
        toast.info('Course generation started');
      } else {
        const error = await response.json();
        toast.error(error.detail || 'Failed to start course generation');
        setIsGenerating(false);
        setShowCostEstimate(false);
      }
    } catch (error) {
      console.error('Error generating course:', error);
      toast.error('Network error. Please check your connection.');
      setIsGenerating(false);
      setShowCostEstimate(false);
    }
  };

  const handleCancel = () => {
    const apiUrl = import.meta.env.VITE_API_URL || import.meta.env.VITE_BACKEND_URL || 'http://localhost:8000';
    
    if (workflowId && isGenerating) {
      // Cancel workflow
      fetch(`${apiUrl}/api/v1/ai/cancel-workflow/${workflowId}`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      }).catch(err => console.error('Error canceling workflow:', err));
    }
    navigate('/dashboard');
  };

  return (
    <div className="max-w-4xl mx-auto p-6">
      {/* Progress Modal */}
      {isGenerating && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50">
          <div className="bg-white border border-gray-200 rounded-2xl p-8 max-w-md w-full mx-4 shadow-xl">
            <div className="text-center">
              <div className="w-16 h-16 bg-indigo-500/20 rounded-full flex items-center justify-center mx-auto mb-4">
                <Loader2 className="w-8 h-8 text-indigo-400 animate-spin" />
              </div>
              <h3 className="text-xl font-semibold text-white mb-2">Generating Course</h3>
              <p className="text-gray-400 mb-6">{currentStep}</p>
              
              {/* Progress Bar */}
              <div className="mb-6">
                <div className="flex justify-between text-sm text-gray-400 mb-2">
                  <span>Progress</span>
                  <span>{progress}%</span>
                </div>
                <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-gradient-to-r from-indigo-500 to-purple-500 transition-all duration-500"
                    style={{ width: `${progress}%` }}
                  />
                </div>
              </div>

              <button
                onClick={handleCancel}
                className="w-full py-2 bg-gray-700 hover:bg-gray-600 text-white rounded-lg transition-colors"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Cost Estimate Modal */}
      {showCostEstimate && !isGenerating && estimatedCost !== null && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50">
          <div className="bg-white border border-gray-200 rounded-2xl p-8 max-w-md w-full mx-4 shadow-xl">
            <div className="text-center">
              <div className="w-16 h-16 bg-emerald-500/20 rounded-full flex items-center justify-center mx-auto mb-4">
                <DollarSign className="w-8 h-8 text-emerald-400" />
              </div>
              <h3 className="text-xl font-semibold text-white mb-2">Cost Estimate</h3>
              <p className="text-gray-400 mb-6">
                This course generation will cost approximately
              </p>
              
              <div className="text-4xl font-bold text-emerald-400 mb-6">
                {estimatedCost} credits
              </div>

              <div className="flex gap-3">
                <button
                  onClick={() => setShowCostEstimate(false)}
                  className="flex-1 py-3 bg-gray-700 hover:bg-gray-600 text-white rounded-lg transition-colors"
                >
                  Cancel
                </button>
                <button
                  onClick={handleSubmit}
                  className="flex-1 py-3 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg transition-colors"
                >
                  Confirm & Generate
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white mb-2">Create New Course</h1>
        <p className="text-gray-400">Generate AI-powered educational content aligned with curriculum standards</p>
      </div>

      <form onSubmit={handleSubmit} className="bg-white rounded-lg p-6 space-y-6 border border-gray-200 shadow-sm">
        {/* Course Title */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            Course Title *
          </label>
          <input
            type="text"
            required
            value={formData.title}
            onChange={(e) => setFormData({ ...formData, title: e.target.value })}
            className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
            placeholder="e.g., Introduction to Algebra"
          />
        </div>

        {/* Subject */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            Subject *
          </label>
          <select
            required
            value={formData.subject}
            onChange={(e) => setFormData({ ...formData, subject: e.target.value })}
            className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
          >
            <option value="">Select a subject</option>
            <option value="Mathematics">Mathematics</option>
            <option value="Science">Science</option>
            <option value="English">English Language Arts</option>
            <option value="Social Studies">Social Studies</option>
            <option value="History">History</option>
            <option value="Geography">Geography</option>
            <option value="Computer Science">Computer Science</option>
            <option value="Art">Art</option>
            <option value="Music">Music</option>
          </select>
        </div>

        {/* Grade Level */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            Grade Level: {formData.gradeLevel}
          </label>
          <input
            type="range"
            min="1"
            max="12"
            value={formData.gradeLevel}
            onChange={(e) => setFormData({ ...formData, gradeLevel: parseInt(e.target.value) })}
            className="w-full"
          />
          <div className="flex justify-between text-xs text-gray-400 mt-1">
            <span>Grade 1</span>
            <span>Grade 12</span>
          </div>
        </div>

        {/* Curriculum Standard */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            Curriculum Standard
          </label>
          <select
            value={formData.curriculum}
            onChange={(e) => setFormData({ ...formData, curriculum: e.target.value })}
            className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
          >
            <option value="Common Core">Common Core State Standards</option>
            <option value="NGSS">Next Generation Science Standards</option>
            <option value="State Standards">State-Specific Standards</option>
            <option value="IB">International Baccalaureate</option>
            <option value="Custom">Custom Curriculum</option>
          </select>
        </div>

        {/* Learning Objectives */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            Learning Objectives *
          </label>
          <textarea
            required
            rows={4}
            value={formData.learningObjectives}
            onChange={(e) => setFormData({ ...formData, learningObjectives: e.target.value })}
            className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
            placeholder="Enter the key learning objectives for this course (one per line)"
          />
          <p className="text-xs text-gray-400 mt-1">
            Example: Students will be able to solve linear equations with one variable
          </p>
        </div>

        {/* Duration */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            Course Duration (weeks): {formData.duration}
          </label>
          <input
            type="range"
            min="1"
            max="16"
            value={formData.duration}
            onChange={(e) => setFormData({ ...formData, duration: parseInt(e.target.value) })}
            className="w-full"
          />
          <div className="flex justify-between text-xs text-gray-400 mt-1">
            <span>1 week</span>
            <span>16 weeks</span>
          </div>
        </div>

        {/* AI Features Info */}
        <div className="bg-indigo-900/30 border border-indigo-500/50 rounded-lg p-4">
          <h3 className="text-sm font-semibold text-indigo-300 mb-2">AI-Powered Features</h3>
          <ul className="text-sm text-gray-300 space-y-1">
            <li>✓ Curriculum-aligned content generation</li>
            <li>✓ Multi-chapter lesson structure</li>
            <li>✓ Interactive H5P activities (quizzes, drag-drop, fill-in-blank)</li>
            <li>✓ Open Educational Resources (OER) integration</li>
            <li>✓ Adaptive difficulty levels</li>
            <li>✓ Assessment and progress tracking</li>
          </ul>
        </div>

        {/* Action Buttons */}
        <div className="flex gap-4">
          <button
            type="submit"
            disabled={isGenerating}
            className="flex-1 bg-indigo-600 hover:bg-indigo-700 disabled:bg-gray-600 disabled:cursor-not-allowed text-white font-medium py-3 px-6 rounded-lg transition-colors flex items-center justify-center gap-2"
          >
            {isGenerating ? (
              <>
                <Loader2 className="w-5 h-5 animate-spin" />
                Generating Course...
              </>
            ) : showCostEstimate ? (
              <>
                <CheckCircle className="w-5 h-5" />
                Confirm & Generate
              </>
            ) : (
              <>
                <Sparkles className="w-5 h-5" />
                Estimate Cost & Generate
              </>
            )}
          </button>
          <button
            type="button"
            onClick={handleCancel}
            disabled={isGenerating}
            className="px-6 py-3 bg-gray-200 hover:bg-gray-300 disabled:bg-gray-100 disabled:cursor-not-allowed text-gray-900 font-medium rounded-lg transition-colors"
          >
            Cancel
          </button>
        </div>
      </form>
    </div>
  );
}
