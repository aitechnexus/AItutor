import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { BookOpen, Plus, Search, ChevronRight, Lock, CheckCircle, Play, Folder, FolderOpen, ChevronDown, Sparkles, Upload } from 'lucide-react';
import BYOBUploadModal from '../components/BYOBUploadModal';
import { useAuthStore } from '../stores/authStore';

interface Chapter {
  id: string;
  title: string;
  description: string;
  order: number;
  is_locked: boolean;
  is_completed: boolean;
  duration_minutes: number;
}

interface Subject {
  id: string;
  name: string;
  description: string;
  chapters: Chapter[];
  total_chapters: number;
  completed_chapters: number;
}

interface GradeLevel {
  id: string;
  name: string;
  subjects: Subject[];
}

export default function CoursesPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { user } = useAuthStore();
  const [searchQuery, setSearchQuery] = useState('');
  const [expandedGrade, setExpandedGrade] = useState<string | null>(null);
  const [expandedSubject, setExpandedSubject] = useState<string | null>(null);
  const [showCreateDropdown, setShowCreateDropdown] = useState(false);
  const [showBYOBModal, setShowBYOBModal] = useState(false);

  // Check if we should open BYOB modal from URL params
  const mode = searchParams.get('mode');
  if (mode === 'byob-upload' && !showBYOBModal) {
    setShowBYOBModal(true);
  }

  // Mock hierarchical data
  const mockGradeLevels: GradeLevel[] = [
    {
      id: '5th-grade',
      name: '5th Grade',
      subjects: [
        {
          id: 'math-5',
          name: 'Mathematics',
          description: 'Master fundamental math concepts',
          total_chapters: 5,
          completed_chapters: 2,
          chapters: [
            {
              id: 'ch1',
              title: 'Chapter 1: Introduction to Fractions',
              description: 'Learn the basics of fractions and their representations',
              order: 1,
              is_locked: false,
              is_completed: true,
              duration_minutes: 30,
            },
            {
              id: 'ch2',
              title: 'Chapter 2: Adding and Subtracting Fractions',
              description: 'Master fraction addition and subtraction',
              order: 2,
              is_locked: false,
              is_completed: true,
              duration_minutes: 45,
            },
            {
              id: 'ch3',
              title: 'Chapter 3: Multiplying Fractions',
              description: 'Learn how to multiply fractions',
              order: 3,
              is_locked: false,
              is_completed: false,
              duration_minutes: 40,
            },
            {
              id: 'ch4',
              title: 'Chapter 4: Dividing Fractions',
              description: 'Understand fraction division',
              order: 4,
              is_locked: true,
              is_completed: false,
              duration_minutes: 40,
            },
            {
              id: 'ch5',
              title: 'Chapter 5: Mixed Numbers and Improper Fractions',
              description: 'Convert between mixed numbers and improper fractions',
              order: 5,
              is_locked: true,
              is_completed: false,
              duration_minutes: 35,
            },
          ],
        },
        {
          id: 'science-5',
          name: 'Science',
          description: 'Explore the natural world',
          total_chapters: 4,
          completed_chapters: 0,
          chapters: [
            {
              id: 'sci-ch1',
              title: 'Chapter 1: The Scientific Method',
              description: 'Learn how scientists investigate the world',
              order: 1,
              is_locked: false,
              is_completed: false,
              duration_minutes: 35,
            },
            {
              id: 'sci-ch2',
              title: 'Chapter 2: Matter and Its Properties',
              description: 'Understand the states of matter',
              order: 2,
              is_locked: true,
              is_completed: false,
              duration_minutes: 40,
            },
            {
              id: 'sci-ch3',
              title: 'Chapter 3: Energy and Motion',
              description: 'Explore different forms of energy',
              order: 3,
              is_locked: true,
              is_completed: false,
              duration_minutes: 45,
            },
            {
              id: 'sci-ch4',
              title: 'Chapter 4: Earth and Space',
              description: 'Study our planet and the solar system',
              order: 4,
              is_locked: true,
              is_completed: false,
              duration_minutes: 50,
            },
          ],
        },
      ],
    },
    {
      id: '6th-grade',
      name: '6th Grade',
      subjects: [
        {
          id: 'math-6',
          name: 'Mathematics',
          description: 'Advanced mathematical concepts',
          total_chapters: 6,
          completed_chapters: 0,
          chapters: [
            {
              id: 'ch6-1',
              title: 'Chapter 1: Ratios and Proportions',
              description: 'Understanding relationships between quantities',
              order: 1,
              is_locked: false,
              is_completed: false,
              duration_minutes: 40,
            },
            {
              id: 'ch6-2',
              title: 'Chapter 2: Percentages',
              description: 'Working with percentages in real-world scenarios',
              order: 2,
              is_locked: true,
              is_completed: false,
              duration_minutes: 35,
            },
            {
              id: 'ch6-3',
              title: 'Chapter 3: Integers',
              description: 'Positive and negative numbers',
              order: 3,
              is_locked: true,
              is_completed: false,
              duration_minutes: 45,
            },
            {
              id: 'ch6-4',
              title: 'Chapter 4: Algebraic Expressions',
              description: 'Introduction to algebra',
              order: 4,
              is_locked: true,
              is_completed: false,
              duration_minutes: 50,
            },
            {
              id: 'ch6-5',
              title: 'Chapter 5: Equations and Inequalities',
              description: 'Solving basic equations',
              order: 5,
              is_locked: true,
              is_completed: false,
              duration_minutes: 45,
            },
            {
              id: 'ch6-6',
              title: 'Chapter 6: Geometry Basics',
              description: 'Shapes, angles, and measurements',
              order: 6,
              is_locked: true,
              is_completed: false,
              duration_minutes: 40,
            },
          ],
        },
      ],
    },
  ];

  const { data: gradeLevels = mockGradeLevels, isLoading } = useQuery<GradeLevel[]>({
    queryKey: ['grade-levels'],
    queryFn: async () => {
      // Replace with real API call
      return mockGradeLevels;
    },
  });

  const toggleGrade = (gradeId: string) => {
    setExpandedGrade(expandedGrade === gradeId ? null : gradeId);
    setExpandedSubject(null);
  };

  const toggleSubject = (subjectId: string) => {
    setExpandedSubject(expandedSubject === subjectId ? null : subjectId);
  };

  const startChapter = (chapterId: string, subjectId: string) => {
    navigate(`/tutorial?chapter=${chapterId}&subject=${subjectId}`);
  };

  const getProgressPercentage = (completed: number, total: number) => {
    return total > 0 ? Math.round((completed / total) * 100) : 0;
  };

  const handleBYOBUploadComplete = (uploadId: string) => {
    console.log('Upload completed:', uploadId);
    // TODO: Navigate to course editor or show success message
  };

  const isAdmin = user?.role === 'admin' || user?.role === 'superadmin';

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white flex items-center gap-3">
            <BookOpen className="h-8 w-8 text-indigo-400" />
            Course Library
          </h1>
          <p className="mt-2 text-gray-400">
            Browse courses by grade level and subject. Complete chapters sequentially to unlock new content.
          </p>
        </div>

        {/* Create Course Button (Admin/Superadmin only) */}
        {isAdmin && (
          <div className="relative">
            <button
              onClick={() => setShowCreateDropdown(!showCreateDropdown)}
              className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-700 hover:to-purple-700 shadow-lg"
            >
              <Plus className="h-5 w-5 mr-2" />
              Create Course
              <ChevronDown className="h-4 w-4 ml-2" />
            </button>

            {/* Dropdown Menu */}
            {showCreateDropdown && (
              <div className="absolute right-0 mt-2 w-72 bg-white rounded-lg shadow-xl border border-gray-200 z-10">
                <div className="py-2">
                  <button
                    onClick={() => {
                      setShowCreateDropdown(false);
                      // TODO: Navigate to AI generate page
                      console.log('AI Generate clicked');
                    }}
                    className="w-full px-4 py-3 text-left hover:bg-indigo-50 transition-colors flex items-start space-x-3"
                  >
                    <div className="p-2 bg-indigo-100 rounded-lg">
                      <Sparkles className="h-5 w-5 text-indigo-600" />
                    </div>
                    <div className="flex-1">
                      <p className="text-sm font-medium text-gray-900">AI Generate</p>
                      <p className="text-xs text-gray-500 mt-0.5">
                        Create from outline (~30-50 credits)
                      </p>
                    </div>
                  </button>

                  <button
                    onClick={() => {
                      setShowCreateDropdown(false);
                      setShowBYOBModal(true);
                    }}
                    className="w-full px-4 py-3 text-left hover:bg-purple-50 transition-colors flex items-start space-x-3"
                  >
                    <div className="p-2 bg-purple-100 rounded-lg">
                      <Upload className="h-5 w-5 text-purple-600" />
                    </div>
                    <div className="flex-1">
                      <p className="text-sm font-medium text-gray-900">Upload Materials (BYOB)</p>
                      <p className="text-xs text-gray-500 mt-0.5">
                        Upload PDF, DOCX, PPT, TXT (~50 credits)
                      </p>
                    </div>
                  </button>
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* BYOB Upload Modal */}
      <BYOBUploadModal
        isOpen={showBYOBModal}
        onClose={() => setShowBYOBModal(false)}
        onUploadComplete={handleBYOBUploadComplete}
      />

      {/* Search */}
      <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-5 w-5 text-gray-400" />
          <input
            type="text"
            placeholder="Search chapters..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-10 pr-4 py-2 bg-gray-900 border border-gray-700 rounded-lg text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>
      </div>

      {/* Course Hierarchy */}
      {isLoading ? (
        <div className="text-center py-12">
          <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-500"></div>
          <p className="mt-4 text-gray-400">Loading courses...</p>
        </div>
      ) : (
        <div className="space-y-4">
          {gradeLevels.map((grade) => (
            <div key={grade.id} className="bg-gray-800 rounded-lg border border-gray-700 overflow-hidden">
              {/* Grade Level Header */}
              <button
                onClick={() => toggleGrade(grade.id)}
                className="w-full flex items-center justify-between p-4 hover:bg-gray-750 transition-colors"
              >
                <div className="flex items-center gap-3">
                  {expandedGrade === grade.id ? (
                    <FolderOpen className="h-6 w-6 text-indigo-400" />
                  ) : (
                    <Folder className="h-6 w-6 text-indigo-400" />
                  )}
                  <div className="text-left">
                    <h2 className="text-xl font-semibold text-white">{grade.name}</h2>
                    <p className="text-sm text-gray-400">{grade.subjects.length} subjects</p>
                  </div>
                </div>
                <ChevronRight
                  className={`h-5 w-5 text-gray-400 transition-transform ${
                    expandedGrade === grade.id ? 'rotate-90' : ''
                  }`}
                />
              </button>

              {/* Subjects */}
              {expandedGrade === grade.id && (
                <div className="border-t border-gray-700">
                  {grade.subjects.map((subject) => (
                    <div key={subject.id} className="border-b border-gray-700 last:border-b-0">
                      {/* Subject Header */}
                      <button
                        onClick={() => toggleSubject(subject.id)}
                        className="w-full flex items-center justify-between p-4 pl-12 hover:bg-gray-750 transition-colors"
                      >
                        <div className="flex items-center gap-3 flex-1">
                          {expandedSubject === subject.id ? (
                            <FolderOpen className="h-5 w-5 text-purple-400" />
                          ) : (
                            <Folder className="h-5 w-5 text-purple-400" />
                          )}
                          <div className="text-left flex-1">
                            <h3 className="text-lg font-semibold text-white">{subject.name}</h3>
                            <p className="text-sm text-gray-400">{subject.description}</p>
                            <div className="flex items-center gap-4 mt-2">
                              <span className="text-xs text-gray-500">
                                {subject.completed_chapters} / {subject.total_chapters} chapters completed
                              </span>
                              <div className="flex-1 max-w-xs h-2 bg-gray-700 rounded-full overflow-hidden">
                                <div
                                  className="h-full bg-gradient-to-r from-indigo-500 to-purple-500 transition-all"
                                  style={{
                                    width: `${getProgressPercentage(
                                      subject.completed_chapters,
                                      subject.total_chapters
                                    )}%`,
                                  }}
                                />
                              </div>
                            </div>
                          </div>
                        </div>
                        <ChevronRight
                          className={`h-5 w-5 text-gray-400 transition-transform ${
                            expandedSubject === subject.id ? 'rotate-90' : ''
                          }`}
                        />
                      </button>

                      {/* Chapters */}
                      {expandedSubject === subject.id && (
                        <div className="bg-gray-900 p-4 pl-16 space-y-3">
                          {subject.chapters.map((chapter) => (
                            <div
                              key={chapter.id}
                              className={`flex items-center justify-between p-4 rounded-lg border ${
                                chapter.is_locked
                                  ? 'border-gray-700 bg-gray-800/50 opacity-60'
                                  : chapter.is_completed
                                  ? 'border-green-600/30 bg-green-600/10'
                                  : 'border-indigo-600/30 bg-indigo-600/10 hover:border-indigo-500 transition-colors'
                              }`}
                            >
                              <div className="flex items-center gap-4 flex-1">
                                {/* Status Icon */}
                                <div className="flex-shrink-0">
                                  {chapter.is_completed ? (
                                    <CheckCircle className="h-6 w-6 text-green-400" />
                                  ) : chapter.is_locked ? (
                                    <Lock className="h-6 w-6 text-gray-500" />
                                  ) : (
                                    <Play className="h-6 w-6 text-indigo-400" />
                                  )}
                                </div>

                                {/* Chapter Info */}
                                <div className="flex-1">
                                  <h4 className="font-medium text-white mb-1">{chapter.title}</h4>
                                  <p className="text-sm text-gray-400 mb-2">{chapter.description}</p>
                                  <div className="flex items-center gap-4 text-xs text-gray-500">
                                    <span>{chapter.duration_minutes} minutes</span>
                                    {chapter.is_locked && (
                                      <span className="text-yellow-500">
                                        🔒 Complete previous chapter to unlock
                                      </span>
                                    )}
                                  </div>
                                </div>

                                {/* Action Button */}
                                <div>
                                  {!chapter.is_locked && (
                                    <button
                                      onClick={() => startChapter(chapter.id, subject.id)}
                                      className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                                        chapter.is_completed
                                          ? 'bg-gray-700 text-white hover:bg-gray-600'
                                          : 'bg-gradient-to-r from-indigo-600 to-purple-600 text-white hover:from-indigo-700 hover:to-purple-700'
                                      }`}
                                    >
                                      {chapter.is_completed ? 'Review' : 'Start'}
                                    </button>
                                  )}
                                </div>
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
