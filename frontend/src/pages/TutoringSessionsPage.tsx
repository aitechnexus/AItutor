import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { 
  GraduationCap, 
  Search, 
  Filter, 
  BookOpen,
  Play,
  Users,
  Lock,
  Unlock
} from 'lucide-react';

interface Chapter {
  id: string;
  title: string;
  description: string;
  order: number;
  is_locked: boolean;
  is_completed: boolean;
  duration_minutes: number;
}

interface Course {
  id: string;
  title: string;
  description: string;
  subject: string;
  grade_level: string;
  is_published: boolean;
  created_at: string;
  student_count?: number;
  chapters: Chapter[];
  unlocked_chapters: number;
  total_chapters: number;
}

export default function TutoringSessionsPage() {
  const navigate = useNavigate();
  const [searchQuery, setSearchQuery] = useState('');
  const [filterSubject, setFilterSubject] = useState('all');

  // Mock data with chapters
  const mockCourses: Course[] = [
    {
      id: '1',
      title: 'Introduction to Mathematics - 5th Grade',
      description: 'Master fundamental math concepts with fractions',
      subject: 'Mathematics',
      grade_level: '5th Grade',
      is_published: true,
      created_at: '2024-01-15T10:00:00Z',
      student_count: 24,
      total_chapters: 5,
      unlocked_chapters: 3,
      chapters: [
        {
          id: 'ch1',
          title: 'Chapter 1: Introduction to Fractions',
          description: 'Learn the basics of fractions',
          order: 1,
          is_locked: false,
          is_completed: true,
          duration_minutes: 30,
        },
        {
          id: 'ch2',
          title: 'Chapter 2: Adding and Subtracting Fractions',
          description: 'Master fraction operations',
          order: 2,
          is_locked: false,
          is_completed: true,
          duration_minutes: 45,
        },
        {
          id: 'ch3',
          title: 'Chapter 3: Multiplying Fractions',
          description: 'Learn multiplication',
          order: 3,
          is_locked: false,
          is_completed: false,
          duration_minutes: 40,
        },
        {
          id: 'ch4',
          title: 'Chapter 4: Dividing Fractions',
          description: 'Understand division',
          order: 4,
          is_locked: true,
          is_completed: false,
          duration_minutes: 40,
        },
        {
          id: 'ch5',
          title: 'Chapter 5: Mixed Numbers',
          description: 'Convert between forms',
          order: 5,
          is_locked: true,
          is_completed: false,
          duration_minutes: 35,
        },
      ],
    },
    {
      id: '2',
      title: 'Science Fundamentals - 5th Grade',
      description: 'Explore the natural world through scientific inquiry',
      subject: 'Science',
      grade_level: '5th Grade',
      is_published: true,
      created_at: '2024-01-20T10:00:00Z',
      student_count: 18,
      total_chapters: 4,
      unlocked_chapters: 1,
      chapters: [
        {
          id: 'sci-ch1',
          title: 'Chapter 1: The Scientific Method',
          description: 'Learn how scientists investigate',
          order: 1,
          is_locked: false,
          is_completed: false,
          duration_minutes: 35,
        },
        {
          id: 'sci-ch2',
          title: 'Chapter 2: Matter and Properties',
          description: 'Understand states of matter',
          order: 2,
          is_locked: true,
          is_completed: false,
          duration_minutes: 40,
        },
        {
          id: 'sci-ch3',
          title: 'Chapter 3: Energy and Motion',
          description: 'Explore energy forms',
          order: 3,
          is_locked: true,
          is_completed: false,
          duration_minutes: 45,
        },
        {
          id: 'sci-ch4',
          title: 'Chapter 4: Earth and Space',
          description: 'Study our planet',
          order: 4,
          is_locked: true,
          is_completed: false,
          duration_minutes: 50,
        },
      ],
    },
  ];

  const { data: courses = mockCourses, isLoading } = useQuery<Course[]>({
    queryKey: ['courses-with-chapters'],
    queryFn: async () => {
      return mockCourses;
    },
  });

  // Filter only published courses
  const publishedCourses = courses.filter(course => course.is_published);

  const filteredCourses = publishedCourses.filter(course => {
    const matchesSearch = 
      course.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      course.description.toLowerCase().includes(searchQuery.toLowerCase()) ||
      course.subject.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesSubject = filterSubject === 'all' || course.subject === filterSubject;
    return matchesSearch && matchesSubject;
  });

  const subjects = Array.from(new Set(publishedCourses.map(c => c.subject)));

  const watchLesson = (courseId: string, chapterId: string) => {
    navigate(`/tutorial?courseId=${courseId}&chapterId=${chapterId}`);
  };

  const startInteractive = (courseId: string, chapterId: string) => {
    navigate(`/tutoring?courseId=${courseId}&chapterId=${chapterId}`);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white flex items-center gap-3">
            <GraduationCap className="h-8 w-8 text-indigo-400" />
            Start Tutoring Session
          </h1>
          <p className="mt-2 text-gray-400">
            Choose a chapter to begin an AI-powered tutoring session
          </p>
        </div>
      </div>

      {/* Filters */}
      <div className="bg-white rounded-lg p-4 border border-gray-200 shadow-sm">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* Search */}
          <div className="relative">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-5 w-5 text-gray-400" aria-hidden="true" />
            <input
              type="text"
              placeholder="Search courses..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              aria-label="Search courses by title, description, or subject"
              className="w-full pl-10 pr-4 py-2 bg-white border border-gray-300 rounded-lg text-gray-900 placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>

          {/* Subject Filter */}
          <div className="relative">
            <Filter className="absolute left-3 top-1/2 transform -translate-y-1/2 h-5 w-5 text-gray-400" aria-hidden="true" />
            <select
              value={filterSubject}
              onChange={(e) => setFilterSubject(e.target.value)}
              aria-label="Filter courses by subject"
              className="w-full pl-10 pr-4 py-2 bg-white border border-gray-300 rounded-lg text-gray-900 focus:outline-none focus:ring-2 focus:ring-indigo-500 appearance-none cursor-pointer"
            >
              <option value="all">All Subjects</option>
              {subjects.map(subject => (
                <option key={subject} value={subject}>{subject}</option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4" role="region" aria-label="Course statistics">
        <div className="bg-white rounded-lg p-4 border border-gray-200 shadow-sm">
          <div className="text-gray-600 text-sm" id="stat-courses">Available Courses</div>
          <div className="text-2xl font-bold text-gray-900 mt-1" aria-labelledby="stat-courses">{publishedCourses.length}</div>
        </div>
        <div className="bg-white rounded-lg p-4 border border-gray-200 shadow-sm">
          <div className="text-gray-600 text-sm" id="stat-subjects">Subjects</div>
          <div className="text-2xl font-bold text-indigo-600 mt-1" aria-labelledby="stat-subjects">{subjects.length}</div>
        </div>
        <div className="bg-white rounded-lg p-4 border border-gray-200 shadow-sm">
          <div className="text-gray-600 text-sm" id="stat-students">Total Students</div>
          <div className="text-2xl font-bold text-green-600 mt-1" aria-labelledby="stat-students">
            {publishedCourses.reduce((sum, c) => sum + (c.student_count || 0), 0)}
          </div>
        </div>
      </div>

      {/* Course List with Chapters */}
      {isLoading ? (
        <div className="text-center py-12">
          <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-500"></div>
          <p className="mt-4 text-gray-400">Loading courses...</p>
        </div>
      ) : filteredCourses.length === 0 ? (
        <div className="bg-white rounded-lg p-12 text-center border border-gray-200 shadow-sm">
          <GraduationCap className="h-16 w-16 text-gray-400 mx-auto mb-4" />
          <h3 className="text-xl font-semibold text-gray-900 mb-2">No courses available</h3>
          <p className="text-gray-400 mb-6">
            {searchQuery || filterSubject !== 'all'
              ? 'Try adjusting your filters'
              : 'No published courses available for tutoring sessions'}
          </p>
        </div>
      ) : (
        <div className="space-y-6">
          {filteredCourses.map((course) => {
            // Filter chapters - only show unlocked chapters
            const availableChapters = course.chapters.filter(ch => !ch.is_locked);

            return (
              <div
                key={course.id}
                className="bg-white rounded-lg border border-gray-200 overflow-hidden shadow-sm"
              >
                {/* Course Header */}
                <div className="p-6 border-b border-gray-700">
                  <div className="flex items-start justify-between mb-3">
                    <div className="flex-1">
                      <h3 className="text-xl font-semibold text-white mb-2">
                        {course.title}
                      </h3>
                      <p className="text-sm text-gray-300 mb-3">
                        {course.description}
                      </p>
                    </div>
                  </div>

                  {/* Course Meta */}
                  <div className="flex items-center gap-4">
                    <span className="px-3 py-1 bg-indigo-600/20 text-indigo-400 rounded-full text-sm font-medium">
                      {course.subject}
                    </span>
                    <span className="text-sm text-gray-400">{course.grade_level}</span>
                    <div className="flex items-center gap-1 text-sm text-gray-400">
                      <Users className="h-4 w-4" />
                      <span>{course.student_count || 0} students</span>
                    </div>
                    <div className="flex items-center gap-1 text-sm text-gray-400">
                      <BookOpen className="h-4 w-4" />
                      <span>{availableChapters.length}/{course.total_chapters} chapters available</span>
                    </div>
                  </div>
                </div>

                {/* Chapters List */}
                <div className="p-6">
                  {availableChapters.length === 0 ? (
                    <div className="text-center py-8">
                      <Lock className="h-12 w-12 text-gray-600 mx-auto mb-3" />
                      <p className="text-gray-400">No unlocked chapters available</p>
                      <p className="text-sm text-gray-500 mt-1">Complete previous chapters to unlock more</p>
                    </div>
                  ) : (
                    <div className="space-y-3">
                      {availableChapters.map((chapter) => (
                        <div
                          key={chapter.id}
                          className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 p-4 bg-gray-50 rounded-lg border border-gray-200 hover:border-indigo-500 transition-all"
                        >
                          <div className="flex items-center gap-4 flex-1 w-full">
                            {/* Status Icon */}
                            <div className="flex-shrink-0">
                              {chapter.is_completed ? (
                                <div className="w-10 h-10 rounded-full bg-green-600/20 flex items-center justify-center">
                                  <span className="text-green-400 text-lg" role="img" aria-label="Completed">✅</span>
                                </div>
                              ) : chapter.is_locked ? (
                                <div className="w-10 h-10 rounded-full bg-gray-700 flex items-center justify-center">
                                  <Lock className="h-5 w-5 text-gray-500" aria-hidden="true" />
                                </div>
                              ) : (
                                <div className="w-10 h-10 rounded-full bg-indigo-600/20 flex items-center justify-center">
                                  <Unlock className="h-5 w-5 text-indigo-400" aria-hidden="true" />
                                </div>
                              )}
                            </div>

                            {/* Chapter Info */}
                            <div className="flex-1">
                              <h4 className="text-white font-medium mb-1">
                                {chapter.title}
                              </h4>
                              <p className="text-sm text-gray-300 mb-2">
                                {chapter.description}
                              </p>
                              <div className="flex items-center gap-3 text-xs text-gray-300">
                                <span>Chapter {chapter.order}</span>
                                <span>•</span>
                                <span>{chapter.duration_minutes} minutes</span>
                                {chapter.is_completed && (
                                  <>
                                    <span>•</span>
                                    <span className="text-green-400">Completed</span>
                                  </>
                                )}
                              </div>
                            </div>
                          </div>

                          {/* Action Buttons */}
                          <div className="w-full sm:w-auto flex flex-col sm:flex-row gap-2">
                            <button
                              onClick={() => watchLesson(course.id, chapter.id)}
                              disabled={chapter.is_locked}
                              aria-label={`Watch lesson for ${chapter.title}`}
                              className={`flex items-center justify-center gap-2 px-4 py-2 rounded-lg font-medium transition-all focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-gray-900 ${
                                chapter.is_locked
                                  ? 'bg-gray-700 text-gray-500 cursor-not-allowed focus:ring-gray-600'
                                  : 'bg-indigo-600 text-white hover:bg-indigo-700 focus:ring-indigo-500'
                              }`}
                            >
                              <Play className="h-4 w-4" aria-hidden="true" />
                              Watch Lesson
                            </button>
                            <button
                              onClick={() => startInteractive(course.id, chapter.id)}
                              disabled={chapter.is_locked}
                              aria-label={`Start interactive session for ${chapter.title}`}
                              className={`flex items-center justify-center gap-2 px-4 py-2 rounded-lg font-medium transition-all focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-gray-900 ${
                                chapter.is_locked
                                  ? 'bg-gray-700 text-gray-500 cursor-not-allowed focus:ring-gray-600'
                                  : chapter.is_completed
                                  ? 'bg-green-600/20 text-green-400 hover:bg-green-600/30 border border-green-500/30 focus:ring-green-500'
                                  : 'bg-gradient-to-r from-purple-600 to-pink-600 text-white hover:from-purple-700 hover:to-pink-700 shadow-lg shadow-purple-500/30 focus:ring-purple-500'
                              }`}
                            >
                              <Users className="h-4 w-4" aria-hidden="true" />
                              Interactive
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
