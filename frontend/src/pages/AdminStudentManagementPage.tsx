import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { 
  Users, Plus, Search, Edit, Trash2, Lock, Unlock, 
  Download, Upload, RotateCcw, BookOpen, Key, Shield
} from 'lucide-react';
import { useAuthStore } from '../stores/authStore';

interface Student {
  id: string;
  email: string;
  full_name: string;
  tenant_id: string;
  tenant_name: string;
  is_active: boolean;
  created_at: string;
  last_login: string | null;
}

export default function AdminStudentManagementPage() {
  const { user } = useAuthStore();
  const queryClient = useQueryClient();
  
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedStudents, setSelectedStudents] = useState<string[]>([]);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showImportModal, setShowImportModal] = useState(false);
  
  const isSuperAdmin = user?.role === 'superadmin';
  
  // Mock data for demonstration
  const mockStudents: Student[] = [
    {
      id: '1',
      email: 'john.doe@school.com',
      full_name: 'John Doe',
      tenant_id: user?.tenant_id || '',
      tenant_name: 'School A',
      is_active: true,
      created_at: '2024-01-15T10:00:00Z',
      last_login: '2024-02-10T14:30:00Z'
    },
    {
      id: '2',
      email: 'jane.smith@school.com',
      full_name: 'Jane Smith',
      tenant_id: user?.tenant_id || '',
      tenant_name: 'School A',
      is_active: true,
      created_at: '2024-01-20T10:00:00Z',
      last_login: '2024-02-11T09:15:00Z'
    },
    {
      id: '3',
      email: 'bob.johnson@school.com',
      full_name: 'Bob Johnson',
      tenant_id: user?.tenant_id || '',
      tenant_name: 'School A',
      is_active: false,
      created_at: '2024-02-01T10:00:00Z',
      last_login: null
    }
  ];
  
  // Fetch students
  const { data: studentsData = { students: mockStudents, pagination: { total: 3 } }, isLoading } = useQuery({
    queryKey: ['admin-students', searchQuery],
    queryFn: async () => {
      // TODO: Replace with real API call
      return { students: mockStudents, pagination: { total: 3, page: 1, limit: 50, pages: 1 } };
    }
  });
  
  const handleSelectAll = () => {
    if (selectedStudents.length === studentsData?.students.length) {
      setSelectedStudents([]);
    } else {
      setSelectedStudents(studentsData?.students.map((s: Student) => s.id) || []);
    }
  };
  
  const handleSelectStudent = (studentId: string) => {
    setSelectedStudents(prev =>
      prev.includes(studentId)
        ? prev.filter(id => id !== studentId)
        : [...prev, studentId]
    );
  };
  
  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center">
            <Users className="h-8 w-8 text-indigo-600 mr-3" />
            Student Management
          </h1>
          <p className="mt-1 text-sm text-gray-500">
            {isSuperAdmin 
              ? 'Manage students across all tenants' 
              : 'Manage students in your organization'}
          </p>
        </div>
        
        <div className="flex space-x-3">
          <button
            onClick={() => setShowImportModal(true)}
            className="inline-flex items-center px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 bg-white hover:bg-gray-50"
          >
            <Upload className="h-4 w-4 mr-2" />
            Import CSV
          </button>
          
          <button
            onClick={() => setShowCreateModal(true)}
            className="inline-flex items-center px-4 py-2 border border-transparent rounded-md text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700"
          >
            <Plus className="h-4 w-4 mr-2" />
            Add Student
          </button>
        </div>
      </div>
      
      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white rounded-lg shadow p-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-500">Total Students</p>
              <p className="text-2xl font-bold text-gray-900">{studentsData.pagination.total}</p>
            </div>
            <Users className="h-8 w-8 text-indigo-600" />
          </div>
        </div>
        
        <div className="bg-white rounded-lg shadow p-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-500">Active</p>
              <p className="text-2xl font-bold text-green-600">
                {studentsData.students.filter((s: Student) => s.is_active).length}
              </p>
            </div>
            <Unlock className="h-8 w-8 text-green-600" />
          </div>
        </div>
        
        <div className="bg-white rounded-lg shadow p-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-500">Inactive</p>
              <p className="text-2xl font-bold text-red-600">
                {studentsData.students.filter((s: Student) => !s.is_active).length}
              </p>
            </div>
            <Lock className="h-8 w-8 text-red-600" />
          </div>
        </div>
        
        <div className="bg-white rounded-lg shadow p-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-500">Selected</p>
              <p className="text-2xl font-bold text-indigo-600">{selectedStudents.length}</p>
            </div>
            <Shield className="h-8 w-8 text-indigo-600" />
          </div>
        </div>
      </div>
      
      {/* Search and Filters */}
      <div className="bg-white rounded-lg shadow p-4">
        <div className="flex items-center space-x-4">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-5 w-5 text-gray-400" />
            <input
              type="text"
              placeholder="Search by name or email..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-md focus:ring-indigo-500 focus:border-indigo-500"
            />
          </div>
          
          {selectedStudents.length > 0 && (
            <div className="flex items-center space-x-2">
              <span className="text-sm text-gray-600">
                {selectedStudents.length} selected
              </span>
              
              <button
                onClick={() => console.log('Bulk activate')}
                className="inline-flex items-center px-3 py-1 border border-gray-300 rounded-md text-sm text-gray-700 bg-white hover:bg-gray-50"
              >
                <Unlock className="h-4 w-4 mr-1" />
                Activate
              </button>
              
              <button
                onClick={() => console.log('Bulk deactivate')}
                className="inline-flex items-center px-3 py-1 border border-gray-300 rounded-md text-sm text-gray-700 bg-white hover:bg-gray-50"
              >
                <Lock className="h-4 w-4 mr-1" />
                Deactivate
              </button>
            </div>
          )}
        </div>
      </div>
      
      {/* Students Table */}
      <div className="bg-white rounded-lg shadow overflow-hidden">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-6 py-3 text-left">
                <input
                  type="checkbox"
                  checked={selectedStudents.length === studentsData?.students.length}
                  onChange={handleSelectAll}
                  className="rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
                />
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Student
              </th>
              {isSuperAdmin && (
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Tenant
                </th>
              )}
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Status
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Last Login
              </th>
              <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                Actions
              </th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {isLoading ? (
              <tr>
                <td colSpan={isSuperAdmin ? 6 : 5} className="px-6 py-4 text-center text-gray-500">
                  Loading...
                </td>
              </tr>
            ) : studentsData?.students.length === 0 ? (
              <tr>
                <td colSpan={isSuperAdmin ? 6 : 5} className="px-6 py-4 text-center text-gray-500">
                  No students found
                </td>
              </tr>
            ) : (
              studentsData?.students.map((student: Student) => (
                <tr key={student.id} className="hover:bg-gray-50">
                  <td className="px-6 py-4">
                    <input
                      type="checkbox"
                      checked={selectedStudents.includes(student.id)}
                      onChange={() => handleSelectStudent(student.id)}
                      className="rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
                    />
                  </td>
                  <td className="px-6 py-4">
                    <div>
                      <div className="text-sm font-medium text-gray-900">
                        {student.full_name}
                      </div>
                      <div className="text-sm text-gray-500">
                        {student.email}
                      </div>
                    </div>
                  </td>
                  {isSuperAdmin && (
                    <td className="px-6 py-4 text-sm text-gray-900">
                      {student.tenant_name}
                    </td>
                  )}
                  <td className="px-6 py-4">
                    <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                      student.is_active
                        ? 'bg-green-100 text-green-800'
                        : 'bg-red-100 text-red-800'
                    }`}>
                      {student.is_active ? 'Active' : 'Inactive'}
                    </span>
                  </td>
                  <td className="px-6 py-4 text-sm text-gray-500">
                    {student.last_login 
                      ? new Date(student.last_login).toLocaleDateString()
                      : 'Never'}
                  </td>
                  <td className="px-6 py-4 text-right text-sm font-medium">
                    <div className="flex justify-end space-x-2">
                      <button
                        onClick={() => console.log('View progress', student.id)}
                        className="text-indigo-600 hover:text-indigo-900"
                        title="View Progress"
                      >
                        <BookOpen className="h-4 w-4" />
                      </button>
                      
                      <button
                        onClick={() => console.log('Reset password', student.id)}
                        className="text-purple-600 hover:text-purple-900"
                        title="Reset Password"
                      >
                        <Key className="h-4 w-4" />
                      </button>
                      
                      <button
                        onClick={() => console.log('Edit', student.id)}
                        className="text-gray-600 hover:text-gray-900"
                        title="Edit"
                      >
                        <Edit className="h-4 w-4" />
                      </button>
                      
                      <button
                        onClick={() => {
                          if (confirm('Are you sure you want to delete this student?')) {
                            console.log('Delete', student.id);
                          }
                        }}
                        className="text-red-600 hover:text-red-900"
                        title="Delete"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
