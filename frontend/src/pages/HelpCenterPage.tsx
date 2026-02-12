import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
    Search,
    ChevronDown,
    ChevronRight,
    BookOpen,
    MessageCircle,
    Zap,
    CreditCard,
    Users,
    Shield,
    ExternalLink,
    Mail,
    Phone,
    Clock,
} from 'lucide-react';

interface FAQItem {
    question: string;
    answer: string;
}

interface Category {
    id: string;
    name: string;
    icon: React.ElementType;
    description: string;
    articles: { title: string; slug: string }[];
}

const CATEGORIES: Category[] = [
    {
        id: 'getting-started',
        name: 'Getting Started',
        icon: BookOpen,
        description: 'Learn the basics of AITutor',
        articles: [
            { title: 'Quick Start Guide', slug: 'quick-start' },
            { title: 'Creating Your First Course', slug: 'first-course' },
            { title: 'Dashboard Overview', slug: 'dashboard-overview' },
            { title: 'Understanding AI Tutoring', slug: 'ai-tutoring' },
        ],
    },
    {
        id: 'ai-features',
        name: 'AI Features',
        icon: Zap,
        description: 'Get the most out of AI capabilities',
        articles: [
            { title: 'Course Generation Guide', slug: 'course-generation' },
            { title: 'AI Avatar Creation', slug: 'avatar-creation' },
            { title: 'Voice Cloning Setup', slug: 'voice-cloning' },
            { title: 'Interactive Tutoring Sessions', slug: 'tutoring-sessions' },
        ],
    },
    {
        id: 'billing',
        name: 'Billing & Plans',
        icon: CreditCard,
        description: 'Subscriptions and payments',
        articles: [
            { title: 'Understanding Your Plan', slug: 'understanding-plans' },
            { title: 'Upgrading Your Subscription', slug: 'upgrading' },
            { title: 'Payment Methods', slug: 'payment-methods' },
            { title: 'Billing FAQ', slug: 'billing-faq' },
        ],
    },
    {
        id: 'team',
        name: 'Team Management',
        icon: Users,
        description: 'Manage your organization',
        articles: [
            { title: 'Adding Team Members', slug: 'adding-members' },
            { title: 'Roles and Permissions', slug: 'roles-permissions' },
            { title: 'User Limits', slug: 'user-limits' },
            { title: 'Removing Users', slug: 'removing-users' },
        ],
    },
    {
        id: 'security',
        name: 'Security & Privacy',
        icon: Shield,
        description: 'Keep your data safe',
        articles: [
            { title: 'Security Best Practices', slug: 'security-best-practices' },
            { title: 'Two-Factor Authentication', slug: '2fa' },
            { title: 'Data Privacy', slug: 'data-privacy' },
            { title: 'Compliance (FERPA/GDPR)', slug: 'compliance' },
        ],
    },
];

const FAQS: FAQItem[] = [
    {
        question: 'How does AI course generation work?',
        answer: 'Our AI analyzes your input topic and learning objectives to create comprehensive course content. It uses advanced language models to generate lessons, quizzes, and interactive materials tailored to your specified audience level.',
    },
    {
        question: 'Can I customize the AI-generated content?',
        answer: 'Absolutely! All AI-generated content is fully editable. You can modify text, add your own materials, rearrange sections, and personalize the content to match your teaching style.',
    },
    {
        question: 'What happens if I exceed my usage limits?',
        answer: 'You\'ll receive notifications when approaching your limits. If exceeded, you can either upgrade your plan or wait for the next billing cycle. We won\'t charge you automatically for overages without your consent.',
    },
    {
        question: 'Is my data secure?',
        answer: 'Yes, we use industry-standard encryption for all data at rest and in transit. We\'re SOC 2 compliant and follow best practices for data security. Your content is never shared with third parties.',
    },
    {
        question: 'Can I cancel my subscription anytime?',
        answer: 'Yes, you can cancel your subscription at any time from your billing settings. You\'ll continue to have access until the end of your current billing period.',
    },
    {
        question: 'How does multi-tenant work?',
        answer: 'Each organization (tenant) has completely isolated data. Team members only see content from their own organization, ensuring privacy and security across all accounts.',
    },
];

// FAQ Accordion Component
function FAQAccordion({ item }: { item: FAQItem }) {
    const [isOpen, setIsOpen] = useState(false);

    return (
        <div className="border border-gray-700 rounded-lg overflow-hidden">
            <button
                onClick={() => setIsOpen(!isOpen)}
                className="w-full flex items-center justify-between p-4 text-left hover:bg-gray-800/50 transition-colors"
            >
                <span className="text-white font-medium">{item.question}</span>
                <ChevronDown
                    className={`w-5 h-5 text-gray-400 transition-transform ${isOpen ? 'rotate-180' : ''}`}
                />
            </button>
            {isOpen && (
                <div className="px-4 pb-4 text-gray-400">
                    {item.answer}
                </div>
            )}
        </div>
    );
}

// Category Card Component
function CategoryCard({ category }: { category: Category }) {
    const Icon = category.icon;

    return (
        <div className="bg-gray-800/50 border border-gray-700 rounded-xl p-6 hover:border-gray-600 transition-colors">
            <div className="flex items-center gap-3 mb-4">
                <div className="w-10 h-10 bg-indigo-500/20 rounded-lg flex items-center justify-center">
                    <Icon className="w-5 h-5 text-indigo-400" />
                </div>
                <div>
                    <h3 className="text-lg font-semibold text-white">{category.name}</h3>
                    <p className="text-sm text-gray-400">{category.description}</p>
                </div>
            </div>
            <ul className="space-y-2">
                {category.articles.map((article) => (
                    <li key={article.slug}>
                        <Link
                            to={`/help/article/${article.slug}`}
                            className="flex items-center justify-between text-gray-300 hover:text-white transition-colors py-1"
                        >
                            <span>{article.title}</span>
                            <ChevronRight className="w-4 h-4 text-gray-500" />
                        </Link>
                    </li>
                ))}
            </ul>
        </div>
    );
}

export default function HelpCenterPage() {
    const [searchQuery, setSearchQuery] = useState('');

    const filteredFAQs = FAQS.filter(
        (faq) =>
            faq.question.toLowerCase().includes(searchQuery.toLowerCase()) ||
            faq.answer.toLowerCase().includes(searchQuery.toLowerCase())
    );

    return (
        <div className="min-h-screen bg-gray-900">
            {/* Hero Section */}
            <div className="bg-gradient-to-b from-indigo-900/50 to-transparent pt-12 pb-16 px-6">
                <div className="max-w-4xl mx-auto text-center">
                    <h1 className="text-4xl font-bold text-white mb-4">How can we help you?</h1>
                    <p className="text-gray-400 mb-8">
                        Search our documentation or browse categories below
                    </p>

                    {/* Search */}
                    <div className="relative max-w-xl mx-auto">
                        <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500" />
                        <input
                            type="text"
                            value={searchQuery}
                            onChange={(e) => setSearchQuery(e.target.value)}
                            placeholder="Search for articles, guides, and more..."
                            className="w-full pl-12 pr-4 py-4 bg-gray-800/50 border border-gray-700 rounded-xl text-white placeholder-gray-500 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
                        />
                    </div>
                </div>
            </div>

            {/* Main Content */}
            <div className="max-w-6xl mx-auto px-6 pb-16">
                {/* Categories Grid */}
                <div className="mb-16">
                    <h2 className="text-2xl font-semibold text-white mb-6">Browse by Category</h2>
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                        {CATEGORIES.map((category) => (
                            <CategoryCard key={category.id} category={category} />
                        ))}
                    </div>
                </div>

                {/* FAQ Section */}
                <div className="mb-16">
                    <h2 className="text-2xl font-semibold text-white mb-6">Frequently Asked Questions</h2>
                    <div className="space-y-3">
                        {(searchQuery ? filteredFAQs : FAQS).map((faq, index) => (
                            <FAQAccordion key={index} item={faq} />
                        ))}
                        {searchQuery && filteredFAQs.length === 0 && (
                            <p className="text-gray-400 text-center py-8">
                                No results found for "{searchQuery}"
                            </p>
                        )}
                    </div>
                </div>

                {/* Contact Support */}
                <div className="bg-gradient-to-r from-indigo-900/50 to-purple-900/50 border border-indigo-700/50 rounded-2xl p-8">
                    <div className="flex flex-col md:flex-row items-center justify-between gap-6">
                        <div className="text-center md:text-left">
                            <h2 className="text-2xl font-semibold text-white mb-2">Still need help?</h2>
                            <p className="text-gray-400">
                                Our support team is here to help you with any questions
                            </p>
                        </div>
                        <div className="flex flex-col sm:flex-row gap-4">
                            <Link
                                to="/contact"
                                className="flex items-center justify-center gap-2 px-6 py-3 bg-white text-gray-900 font-medium rounded-lg hover:bg-gray-100 transition-colors"
                            >
                                <MessageCircle className="w-5 h-5" />
                                Contact Support
                            </Link>
                            <a
                                href="mailto:support@aitutor.com"
                                className="flex items-center justify-center gap-2 px-6 py-3 bg-gray-800 text-white font-medium rounded-lg hover:bg-gray-700 transition-colors"
                            >
                                <Mail className="w-5 h-5" />
                                Email Us
                            </a>
                        </div>
                    </div>

                    {/* Contact Info */}
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-6 mt-8 pt-8 border-t border-indigo-700/50">
                        <div className="flex items-center gap-3">
                            <Mail className="w-5 h-5 text-indigo-400" />
                            <div>
                                <p className="text-gray-400 text-sm">Email</p>
                                <p className="text-white">support@aitutor.com</p>
                            </div>
                        </div>
                        <div className="flex items-center gap-3">
                            <Phone className="w-5 h-5 text-indigo-400" />
                            <div>
                                <p className="text-gray-400 text-sm">Phone</p>
                                <p className="text-white">+1 (555) 123-4567</p>
                            </div>
                        </div>
                        <div className="flex items-center gap-3">
                            <Clock className="w-5 h-5 text-indigo-400" />
                            <div>
                                <p className="text-gray-400 text-sm">Hours</p>
                                <p className="text-white">Mon-Fri, 9am-6pm EST</p>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
