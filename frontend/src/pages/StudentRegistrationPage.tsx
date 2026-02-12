import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { 
  User, 
  Mail, 
  Lock, 
  GraduationCap, 
  BookOpen, 
  Upload, 
  CheckCircle2,
  ArrowRight,
  ArrowLeft,
  Sparkles,
  CreditCard,
  Eye,
  EyeOff
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';

// Registration schema
const studentRegistrationSchema = z.object({
  // Step 1: Basic Info
  fullName: z.string().min(2, 'Name must be at least 2 characters'),
  email: z.string().email('Invalid email address'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
  confirmPassword: z.string(),
  
  // Step 2: Academic Info
  class: z.string().min(1, 'Please select your class'),
  curriculum: z.string().min(1, 'Please select a curriculum'),
  subjects: z.array(z.string()).min(1, 'Select at least one subject'),
  
  // Step 3: Learning Preference
  learningMode: z.enum(['byod', 'curriculum']),
  
  // Step 4: Subscription
  subscriptionPlan: z.string().min(1, 'Please select a subscription plan'),
}).refine((data) => data.password === data.confirmPassword, {
  message: 'Passwords do not match',
  path: ['confirmPassword'],
});

type StudentRegistrationForm = z.infer<typeof studentRegistrationSchema>;

const CLASSES = [
  '1st Grade', '2nd Grade', '3rd Grade', '4th Grade', '5th Grade',
  '6th Grade', '7th Grade', '8th Grade', '9th Grade', '10th Grade',
  '11th Grade', '12th Grade'
];

const CURRICULUMS = [
  { id: 'cbse', name: 'CBSE', description: 'Central Board of Secondary Education' },
  { id: 'icse', name: 'ICSE', description: 'Indian Certificate of Secondary Education' },
  { id: 'cambridge', name: 'Cambridge', description: 'Cambridge International' },
  { id: 'ib', name: 'IB', description: 'International Baccalaureate' },
  { id: 'state', name: 'State Board', description: 'State Board Curriculum' },
];

const SUBJECTS = [
  'Mathematics', 'Science', 'English', 'Social Studies', 'Hindi',
  'Physics', 'Chemistry', 'Biology', 'Computer Science', 'Economics',
  'History', 'Geography', 'Political Science', 'Accountancy'
];

const SUBSCRIPTION_PLANS = [
  {
    id: 'basic',
    name: 'Basic',
    price: 499,
    currency: '₹',
    period: 'month',
    features: [
      '2 subjects',
      '10 hours/month tutoring',
      'Basic AI tutor',
      'Progress tracking',
      'Email support'
    ],
    popular: false
  },
  {
    id: 'standard',
    name: 'Standard',
    price: 999,
    currency: '₹',
    period: 'month',
    features: [
      '5 subjects',
      '30 hours/month tutoring',
      'Advanced AI tutor',
      'Detailed analytics',
      'Priority support',
      'BYOD support'
    ],
    popular: true
  },
  {
    id: 'premium',
    name: 'Premium',
    price: 1999,
    currency: '₹',
    period: 'month',
    features: [
      'Unlimited subjects',
      'Unlimited tutoring',
      'Premium AI tutor',
      'Advanced analytics',
      '24/7 support',
      'BYOD support',
      'Custom avatars'
    ],
    popular: false
  }
];

export default function StudentRegistrationPage() {
  const navigate = useNavigate();
  const [currentStep, setCurrentStep] = useState(1);
  const [isLoading, setIsLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors },
    trigger,
  } = useForm<StudentRegistrationForm>({
    resolver: zodResolver(studentRegistrationSchema),
    defaultValues: {
      subjects: [],
      learningMode: 'curriculum',
    },
  });

  const selectedSubjects = watch('subjects') || [];
  const learningMode = watch('learningMode');
  const selectedPlan = watch('subscriptionPlan');

  const totalSteps = 4;

  const nextStep = async () => {
    let fieldsToValidate: (keyof StudentRegistrationForm)[] = [];
    
    if (currentStep === 1) {
      fieldsToValidate = ['fullName', 'email', 'password', 'confirmPassword'];
    } else if (currentStep === 2) {
      fieldsToValidate = ['class', 'curriculum', 'subjects'];
    } else if (currentStep === 3) {
      fieldsToValidate = ['learningMode'];
    }

    const isValid = await trigger(fieldsToValidate);
    if (isValid && currentStep < totalSteps) {
      setCurrentStep(currentStep + 1);
    }
  };

  const prevStep = () => {
    if (currentStep > 1) {
      setCurrentStep(currentStep - 1);
    }
  };

  const toggleSubject = (subject: string) => {
    const current = selectedSubjects;
    if (current.includes(subject)) {
      setValue('subjects', current.filter(s => s !== subject));
    } else {
      setValue('subjects', [...current, subject]);
    }
  };

  const onSubmit = async (data: StudentRegistrationForm) => {
    setIsLoading(true);
    
    try {
      // API call to register student
      console.log('Registration data:', data);
      
      // Simulate API call
      await new Promise(resolve => setTimeout(resolve, 2000));
      
      // Redirect to payment or dashboard
      navigate('/dashboard');
    } catch (error) {
      console.error('Registration failed:', error);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-indigo-950 to-slate-950">
      {/* Background Effects */}
      <div className="absolute inset-0 overflow-hidden">
        <div className="absolute -top-40 -left-40 w-96 h-96 bg-indigo-500/20 rounded-full blur-3xl animate-pulse" />
        <div className="absolute -bottom-40 -right-40 w-96 h-96 bg-purple-500/20 rounded-full blur-3xl animate-pulse" style={{ animationDelay: '1s' }} />
      </div>

      <div className="relative min-h-screen flex items-center justify-center px-4 py-12">
        <div className="w-full max-w-4xl">
          {/* Header */}
          <div className="text-center mb-8">
            <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-white/5 border border-white/10 backdrop-blur-sm mb-4">
              <Sparkles className="h-4 w-4 text-indigo-300" />
              <span className="text-white/80 text-sm">Student Registration</span>
            </div>
            <h1 className="text-4xl font-bold text-white mb-2">
              Start Your Learning Journey
            </h1>
            <p className="text-white/60">
              Create your account and choose your personalized learning path
            </p>
          </div>

          {/* Progress Bar */}
          <div className="mb-8">
            <div className="flex items-center justify-between mb-2">
              {[1, 2, 3, 4].map((step) => (
                <div key={step} className="flex items-center flex-1">
                  <div className={`flex items-center justify-center w-10 h-10 rounded-full border-2 transition-all ${
                    currentStep >= step
                      ? 'bg-indigo-600 border-indigo-600 text-white'
                      : 'bg-white/5 border-white/20 text-white/40'
                  }`}>
                    {currentStep > step ? (
                      <CheckCircle2 className="h-5 w-5" />
                    ) : (
                      <span className="text-sm font-semibold">{step}</span>
                    )}
                  </div>
                  {step < 4 && (
                    <div className={`flex-1 h-1 mx-2 rounded-full transition-all ${
                      currentStep > step ? 'bg-indigo-600' : 'bg-white/10'
                    }`} />
                  )}
                </div>
              ))}
            </div>
            <div className="flex justify-between text-xs text-white/60">
              <span>Basic Info</span>
              <span>Academic</span>
              <span>Learning Mode</span>
              <span>Subscription</span>
            </div>
          </div>

          {/* Form Card */}
          <div className="bg-white/95 backdrop-blur-xl rounded-3xl border border-white/20 shadow-2xl p-8">
            <form onSubmit={handleSubmit(onSubmit)}>
              {/* Step 1: Basic Information */}
              {currentStep === 1 && (
                <div className="space-y-6 animate-fadeIn">
                  <div className="text-center mb-6">
                    <User className="h-12 w-12 text-indigo-600 mx-auto mb-3" />
                    <h2 className="text-2xl font-bold text-gray-900">Basic Information</h2>
                    <p className="text-gray-600 mt-1">Tell us about yourself</p>
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Full Name
                    </label>
                    <div className="relative">
                      <User className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-gray-400" />
                      <input
                        {...register('fullName')}
                        type="text"
                        placeholder="John Doe"
                        className="w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                      />
                    </div>
                    {errors.fullName && (
                      <p className="mt-1 text-sm text-red-600">{errors.fullName.message}</p>
                    )}
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Email Address
                    </label>
                    <div className="relative">
                      <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-gray-400" />
                      <input
                        {...register('email')}
                        type="email"
                        placeholder="you@example.com"
                        className="w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                      />
                    </div>
                    {errors.email && (
                      <p className="mt-1 text-sm text-red-600">{errors.email.message}</p>
                    )}
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Password
                    </label>
                    <div className="relative">
                      <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-gray-400" />
                      <input
                        {...register('password')}
                        type={showPassword ? 'text' : 'password'}
                        placeholder="••••••••"
                        className="w-full pl-10 pr-12 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                      />
                      <button
                        type="button"
                        onClick={() => setShowPassword(!showPassword)}
                        className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                      >
                        {showPassword ? <EyeOff className="h-5 w-5" /> : <Eye className="h-5 w-5" />}
                      </button>
                    </div>
                    {errors.password && (
                      <p className="mt-1 text-sm text-red-600">{errors.password.message}</p>
                    )}
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Confirm Password
                    </label>
                    <div className="relative">
                      <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-gray-400" />
                      <input
                        {...register('confirmPassword')}
                        type={showConfirmPassword ? 'text' : 'password'}
                        placeholder="••••••••"
                        className="w-full pl-10 pr-12 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                      />
                      <button
                        type="button"
                        onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                        className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                      >
                        {showConfirmPassword ? <EyeOff className="h-5 w-5" /> : <Eye className="h-5 w-5" />}
                      </button>
                    </div>
                    {errors.confirmPassword && (
                      <p className="mt-1 text-sm text-red-600">{errors.confirmPassword.message}</p>
                    )}
                  </div>
                </div>
              )}

              {/* Step 2: Academic Information */}
              {currentStep === 2 && (
                <div className="space-y-6 animate-fadeIn">
                  <div className="text-center mb-6">
                    <GraduationCap className="h-12 w-12 text-indigo-600 mx-auto mb-3" />
                    <h2 className="text-2xl font-bold text-gray-900">Academic Information</h2>
                    <p className="text-gray-600 mt-1">Help us personalize your learning</p>
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Class/Grade
                    </label>
                    <select
                      {...register('class')}
                      className="w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                    >
                      <option value="">Select your class</option>
                      {CLASSES.map(cls => (
                        <option key={cls} value={cls}>{cls}</option>
                      ))}
                    </select>
                    {errors.class && (
                      <p className="mt-1 text-sm text-red-600">{errors.class.message}</p>
                    )}
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-3">
                      Curriculum
                    </label>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                      {CURRICULUMS.map(curriculum => (
                        <label
                          key={curriculum.id}
                          className="relative flex items-start p-4 border-2 rounded-xl cursor-pointer hover:border-indigo-500 transition-all"
                        >
                          <input
                            {...register('curriculum')}
                            type="radio"
                            value={curriculum.id}
                            className="mt-1 h-4 w-4 text-indigo-600 focus:ring-indigo-500"
                          />
                          <div className="ml-3">
                            <div className="font-medium text-gray-900">{curriculum.name}</div>
                            <div className="text-sm text-gray-500">{curriculum.description}</div>
                          </div>
                        </label>
                      ))}
                    </div>
                    {errors.curriculum && (
                      <p className="mt-1 text-sm text-red-600">{errors.curriculum.message}</p>
                    )}
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-3">
                      Subjects (Select at least one)
                    </label>
                    <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
                      {SUBJECTS.map(subject => (
                        <button
                          key={subject}
                          type="button"
                          onClick={() => toggleSubject(subject)}
                          className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                            selectedSubjects.includes(subject)
                              ? 'bg-indigo-600 text-white'
                              : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                          }`}
                        >
                          {subject}
                        </button>
                      ))}
                    </div>
                    {errors.subjects && (
                      <p className="mt-1 text-sm text-red-600">{errors.subjects.message}</p>
                    )}
                  </div>
                </div>
              )}

              {/* Step 3: Learning Mode */}
              {currentStep === 3 && (
                <div className="space-y-6 animate-fadeIn">
                  <div className="text-center mb-6">
                    <BookOpen className="h-12 w-12 text-indigo-600 mx-auto mb-3" />
                    <h2 className="text-2xl font-bold text-gray-900">Choose Learning Mode</h2>
                    <p className="text-gray-600 mt-1">How would you like to learn?</p>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <label
                      className={`relative flex flex-col p-6 border-2 rounded-2xl cursor-pointer transition-all ${
                        learningMode === 'curriculum'
                          ? 'border-indigo-600 bg-indigo-50'
                          : 'border-gray-200 hover:border-indigo-300'
                      }`}
                    >
                      <input
                        {...register('learningMode')}
                        type="radio"
                        value="curriculum"
                        className="sr-only"
                      />
                      <BookOpen className="h-10 w-10 text-indigo-600 mb-4" />
                      <h3 className="text-lg font-semibold text-gray-900 mb-2">
                        Curriculum-Based
                      </h3>
                      <p className="text-sm text-gray-600 mb-4">
                        Follow structured curriculum (CBSE, ICSE, Cambridge, IB) with pre-designed courses
                      </p>
                      <ul className="space-y-2 text-sm text-gray-600">
                        <li className="flex items-center gap-2">
                          <CheckCircle2 className="h-4 w-4 text-green-600" />
                          Structured learning path
                        </li>
                        <li className="flex items-center gap-2">
                          <CheckCircle2 className="h-4 w-4 text-green-600" />
                          Aligned with board exams
                        </li>
                        <li className="flex items-center gap-2">
                          <CheckCircle2 className="h-4 w-4 text-green-600" />
                          Ready-to-use content
                        </li>
                      </ul>
                    </label>

                    <label
                      className={`relative flex flex-col p-6 border-2 rounded-2xl cursor-pointer transition-all ${
                        learningMode === 'byod'
                          ? 'border-purple-600 bg-purple-50'
                          : 'border-gray-200 hover:border-purple-300'
                      }`}
                    >
                      <input
                        {...register('learningMode')}
                        type="radio"
                        value="byod"
                        className="sr-only"
                      />
                      <Upload className="h-10 w-10 text-purple-600 mb-4" />
                      <h3 className="text-lg font-semibold text-gray-900 mb-2">
                        BYOD (Bring Your Own Documents)
                      </h3>
                      <p className="text-sm text-gray-600 mb-4">
                        Upload your own study materials (PDFs, docs, presentations) for personalized learning
                      </p>
                      <ul className="space-y-2 text-sm text-gray-600">
                        <li className="flex items-center gap-2">
                          <CheckCircle2 className="h-4 w-4 text-green-600" />
                          Custom content
                        </li>
                        <li className="flex items-center gap-2">
                          <CheckCircle2 className="h-4 w-4 text-green-600" />
                          Flexible learning
                        </li>
                        <li className="flex items-center gap-2">
                          <CheckCircle2 className="h-4 w-4 text-green-600" />
                          Your own materials
                        </li>
                      </ul>
                    </label>
                  </div>
                </div>
              )}

              {/* Step 4: Subscription Plan */}
              {currentStep === 4 && (
                <div className="space-y-6 animate-fadeIn">
                  <div className="text-center mb-6">
                    <CreditCard className="h-12 w-12 text-indigo-600 mx-auto mb-3" />
                    <h2 className="text-2xl font-bold text-gray-900">Choose Your Plan</h2>
                    <p className="text-gray-600 mt-1">Select the plan that fits your needs</p>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                    {SUBSCRIPTION_PLANS.map(plan => (
                      <label
                        key={plan.id}
                        className={`relative flex flex-col p-6 border-2 rounded-2xl cursor-pointer transition-all ${
                          selectedPlan === plan.id
                            ? 'border-indigo-600 bg-indigo-50 shadow-lg'
                            : 'border-gray-200 hover:border-indigo-300'
                        } ${plan.popular ? 'ring-2 ring-indigo-600' : ''}`}
                      >
                        {plan.popular && (
                          <div className="absolute -top-3 left-1/2 -translate-x-1/2 px-3 py-1 bg-indigo-600 text-white text-xs font-semibold rounded-full">
                            Most Popular
                          </div>
                        )}
                        <input
                          {...register('subscriptionPlan')}
                          type="radio"
                          value={plan.id}
                          className="sr-only"
                        />
                        <div className="text-center mb-4">
                          <h3 className="text-xl font-bold text-gray-900 mb-2">{plan.name}</h3>
                          <div className="flex items-baseline justify-center gap-1">
                            <span className="text-3xl font-bold text-gray-900">{plan.currency}{plan.price}</span>
                            <span className="text-gray-600">/{plan.period}</span>
                          </div>
                        </div>
                        <ul className="space-y-3 mb-6 flex-1">
                          {plan.features.map((feature, idx) => (
                            <li key={idx} className="flex items-start gap-2 text-sm text-gray-600">
                              <CheckCircle2 className="h-4 w-4 text-green-600 mt-0.5 flex-shrink-0" />
                              <span>{feature}</span>
                            </li>
                          ))}
                        </ul>
                      </label>
                    ))}
                  </div>
                  {errors.subscriptionPlan && (
                    <p className="text-center text-sm text-red-600">{errors.subscriptionPlan.message}</p>
                  )}
                </div>
              )}

              {/* Navigation Buttons */}
              <div className="flex items-center justify-between mt-8 pt-6 border-t border-gray-200">
                <button
                  type="button"
                  onClick={prevStep}
                  disabled={currentStep === 1}
                  className="flex items-center gap-2 px-6 py-3 text-gray-700 bg-gray-100 rounded-xl hover:bg-gray-200 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
                >
                  <ArrowLeft className="h-5 w-5" />
                  Previous
                </button>

                {currentStep < totalSteps ? (
                  <button
                    type="button"
                    onClick={nextStep}
                    className="flex items-center gap-2 px-6 py-3 text-white bg-gradient-to-r from-indigo-600 to-indigo-700 rounded-xl hover:from-indigo-700 hover:to-indigo-800 transition-all shadow-lg shadow-indigo-500/30"
                  >
                    Next
                    <ArrowRight className="h-5 w-5" />
                  </button>
                ) : (
                  <button
                    type="submit"
                    disabled={isLoading}
                    className="flex items-center gap-2 px-8 py-3 text-white bg-gradient-to-r from-green-600 to-green-700 rounded-xl hover:from-green-700 hover:to-green-800 disabled:opacity-50 transition-all shadow-lg shadow-green-500/30"
                  >
                    {isLoading ? (
                      <>
                        <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white" />
                        Processing...
                      </>
                    ) : (
                      <>
                        <CheckCircle2 className="h-5 w-5" />
                        Complete Registration
                      </>
                    )}
                  </button>
                )}
              </div>
            </form>
          </div>

          {/* Footer */}
          <div className="text-center mt-6">
            <p className="text-white/60 text-sm">
              Already have an account?{' '}
              <button
                onClick={() => navigate('/login')}
                className="text-indigo-400 hover:text-indigo-300 font-medium"
              >
                Sign in
              </button>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
