import { useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import {
    CreditCard,
    Check,
    Zap,
    Star,
    Building2,
    FileText,
    Download,
    Loader2,
    CheckCircle,
    AlertCircle,
    ExternalLink,
} from 'lucide-react';
import { api } from '../services/api';
import { useAuthStore } from '../stores/authStore';

interface Plan {
    id: string;
    name: string;
    description: string;
    price: number;
    interval: 'month' | 'year';
    features: string[];
    popular?: boolean;
    limits: {
        ai_calls: number;
        tokens: number;
        avatars: number;
        users: number;
    };
}

interface Invoice {
    id: string;
    date: string;
    amount: number;
    status: 'paid' | 'pending' | 'failed';
    pdf_url: string;
}

interface Subscription {
    plan: string;
    status: 'active' | 'canceled' | 'past_due';
    current_period_end: string;
    cancel_at_period_end: boolean;
}

// Mock plans - in production, fetch from backend
const PLANS: Plan[] = [
    {
        id: 'starter',
        name: 'Starter',
        description: 'Perfect for small teams getting started',
        price: 29,
        interval: 'month',
        features: [
            '1,000 AI calls/month',
            '100,000 tokens/month',
            '5 avatar generations/day',
            'Up to 5 users',
            'Email support',
            'Basic analytics',
        ],
        limits: { ai_calls: 1000, tokens: 100000, avatars: 5, users: 5 },
    },
    {
        id: 'professional',
        name: 'Professional',
        description: 'For growing organizations',
        price: 99,
        interval: 'month',
        features: [
            '5,000 AI calls/month',
            '500,000 tokens/month',
            '20 avatar generations/day',
            'Up to 25 users',
            'Priority email support',
            'Advanced analytics',
            'Custom voice cloning',
            'API access',
        ],
        limits: { ai_calls: 5000, tokens: 500000, avatars: 20, users: 25 },
        popular: true,
    },
    {
        id: 'enterprise',
        name: 'Enterprise',
        description: 'For large organizations with custom needs',
        price: 299,
        interval: 'month',
        features: [
            'Unlimited AI calls',
            '2,000,000 tokens/month',
            '100 avatar generations/day',
            'Unlimited users',
            '24/7 phone & email support',
            'Custom analytics & reporting',
            'Custom voice cloning',
            'Full API access',
            'Dedicated account manager',
            'SSO integration',
            'Custom SLA',
        ],
        limits: { ai_calls: -1, tokens: 2000000, avatars: 100, users: -1 },
    },
];

// Plan Card Component
function PlanCard({
    plan,
    isCurrentPlan,
    onSelect,
    isLoading,
}: {
    plan: Plan;
    isCurrentPlan: boolean;
    onSelect: () => void;
    isLoading: boolean;
}) {
    return (
        <div
            className={`relative bg-gray-800/50 border rounded-2xl p-6 transition-all ${plan.popular
                    ? 'border-indigo-500 shadow-lg shadow-indigo-500/20'
                    : isCurrentPlan
                        ? 'border-emerald-500'
                        : 'border-gray-700 hover:border-gray-600'
                }`}
        >
            {plan.popular && (
                <div className="absolute -top-3 left-1/2 -translate-x-1/2">
                    <span className="bg-indigo-500 text-white text-xs font-medium px-3 py-1 rounded-full">
                        Most Popular
                    </span>
                </div>
            )}

            {isCurrentPlan && (
                <div className="absolute -top-3 right-4">
                    <span className="bg-emerald-500 text-white text-xs font-medium px-3 py-1 rounded-full">
                        Current Plan
                    </span>
                </div>
            )}

            <div className="mb-4">
                <h3 className="text-xl font-semibold text-white">{plan.name}</h3>
                <p className="text-gray-400 text-sm mt-1">{plan.description}</p>
            </div>

            <div className="mb-6">
                <span className="text-4xl font-bold text-white">${plan.price}</span>
                <span className="text-gray-400">/{plan.interval}</span>
            </div>

            <ul className="space-y-3 mb-6">
                {plan.features.map((feature) => (
                    <li key={feature} className="flex items-start gap-2 text-sm">
                        <Check className="w-5 h-5 text-emerald-400 flex-shrink-0 mt-0.5" />
                        <span className="text-gray-300">{feature}</span>
                    </li>
                ))}
            </ul>

            <button
                onClick={onSelect}
                disabled={isCurrentPlan || isLoading}
                className={`w-full py-3 rounded-lg font-medium transition-colors flex items-center justify-center gap-2 ${isCurrentPlan
                        ? 'bg-gray-700 text-gray-400 cursor-not-allowed'
                        : plan.popular
                            ? 'bg-indigo-600 hover:bg-indigo-500 text-white'
                            : 'bg-gray-700 hover:bg-gray-600 text-white'
                    }`}
            >
                {isLoading ? (
                    <Loader2 className="w-5 h-5 animate-spin" />
                ) : isCurrentPlan ? (
                    'Current Plan'
                ) : (
                    <>
                        {plan.id === 'enterprise' ? <Building2 className="w-4 h-4" /> : <Zap className="w-4 h-4" />}
                        {plan.id === 'enterprise' ? 'Contact Sales' : 'Upgrade'}
                    </>
                )}
            </button>
        </div>
    );
}

// Invoice Row Component
function InvoiceRow({ invoice }: { invoice: Invoice }) {
    const statusColors = {
        paid: 'bg-emerald-500/20 text-emerald-400',
        pending: 'bg-amber-500/20 text-amber-400',
        failed: 'bg-red-500/20 text-red-400',
    };

    return (
        <div className="flex items-center justify-between p-4 bg-gray-50 rounded-lg border border-gray-200">
            <div className="flex items-center gap-4">
                <FileText className="w-5 h-5 text-gray-500" />
                <div>
                    <p className="text-white">{new Date(invoice.date).toLocaleDateString()}</p>
                    <p className="text-sm text-gray-400">Invoice #{invoice.id.slice(0, 8)}</p>
                </div>
            </div>
            <div className="flex items-center gap-4">
                <span className={`text-xs px-2 py-1 rounded ${statusColors[invoice.status]}`}>
                    {invoice.status.charAt(0).toUpperCase() + invoice.status.slice(1)}
                </span>
                <span className="text-white font-medium">${invoice.amount.toFixed(2)}</span>
                <a
                    href={invoice.pdf_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="p-2 text-gray-400 hover:text-white transition-colors"
                >
                    <Download className="w-4 h-4" />
                </a>
            </div>
        </div>
    );
}

export default function BillingPage() {
    const { user } = useAuthStore();
    const [selectedPlan, setSelectedPlan] = useState<string | null>(null);
    const [showSuccess, setShowSuccess] = useState(false);

    // Fetch subscription
    const { data: subscription } = useQuery<Subscription>({
        queryKey: ['subscription'],
        queryFn: async () => {
            try {
                const response = await api.get('/billing/subscription');
                return response.data;
            } catch {
                return { plan: 'starter', status: 'active', current_period_end: '', cancel_at_period_end: false };
            }
        },
    });

    // Fetch invoices
    const { data: invoices = [] } = useQuery<Invoice[]>({
        queryKey: ['invoices'],
        queryFn: async () => {
            try {
                const response = await api.get('/billing/invoices');
                return response.data;
            } catch {
                return [];
            }
        },
    });

    // Upgrade mutation
    const upgradeMutation = useMutation({
        mutationFn: (planId: string) => api.post('/billing/upgrade', { plan_id: planId }),
        onSuccess: () => {
            setShowSuccess(true);
            setTimeout(() => setShowSuccess(false), 3000);
        },
    });

    // Customer portal mutation
    const portalMutation = useMutation({
        mutationFn: () => api.post('/billing/portal'),
        onSuccess: (response) => {
            window.open(response.data.url, '_blank');
        },
    });

    const currentPlan = subscription?.plan || 'starter';

    return (
        <div className="min-h-screen bg-gray-50 p-6">
            <div className="max-w-6xl mx-auto">
                {/* Header */}
                <div className="mb-8">
                    <h1 className="text-2xl font-bold text-white">Billing & Subscription</h1>
                    <p className="text-gray-400">Manage your subscription and payment methods</p>
                </div>

                {/* Success Message */}
                {showSuccess && (
                    <div className="mb-6 p-4 bg-emerald-500/20 border border-emerald-500/30 rounded-lg flex items-center gap-3">
                        <CheckCircle className="w-5 h-5 text-emerald-400" />
                        <span className="text-emerald-400">Your subscription has been updated successfully!</span>
                    </div>
                )}

                {/* Current Subscription Card */}
                <div className="bg-white border border-gray-200 rounded-xl p-6 mb-8 shadow-sm">
                    <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                        <div>
                            <div className="flex items-center gap-3 mb-2">
                                <Star className="w-6 h-6 text-indigo-400" />
                                <h2 className="text-xl font-semibold text-white">
                                    {PLANS.find((p) => p.id === currentPlan)?.name || 'Starter'} Plan
                                </h2>
                                {subscription?.status === 'active' && (
                                    <span className="text-xs bg-emerald-500/20 text-emerald-400 px-2 py-1 rounded">Active</span>
                                )}
                            </div>
                            <p className="text-gray-400">
                                {subscription?.current_period_end
                                    ? `Renews on ${new Date(subscription.current_period_end).toLocaleDateString()}`
                                    : 'No active subscription'}
                            </p>
                        </div>
                        <button
                            onClick={() => portalMutation.mutate()}
                            disabled={portalMutation.isPending}
                            className="flex items-center gap-2 px-4 py-2 bg-gray-700 hover:bg-gray-600 text-white rounded-lg transition-colors"
                        >
                            {portalMutation.isPending ? (
                                <Loader2 className="w-4 h-4 animate-spin" />
                            ) : (
                                <>
                                    <CreditCard className="w-4 h-4" />
                                    Manage Payment Methods
                                    <ExternalLink className="w-4 h-4" />
                                </>
                            )}
                        </button>
                    </div>
                </div>

                {/* Plans */}
                <div className="mb-8">
                    <h2 className="text-xl font-semibold text-white mb-6">Available Plans</h2>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                        {PLANS.map((plan) => (
                            <PlanCard
                                key={plan.id}
                                plan={plan}
                                isCurrentPlan={currentPlan === plan.id}
                                onSelect={() => {
                                    if (plan.id === 'enterprise') {
                                        window.location.href = 'mailto:sales@aitutor.com?subject=Enterprise%20Plan%20Inquiry';
                                    } else {
                                        setSelectedPlan(plan.id);
                                        upgradeMutation.mutate(plan.id);
                                    }
                                }}
                                isLoading={upgradeMutation.isPending && selectedPlan === plan.id}
                            />
                        ))}
                    </div>
                </div>

                {/* Billing History */}
                <div className="bg-white border border-gray-200 rounded-xl p-6 shadow-sm">
                    <h2 className="text-xl font-semibold text-gray-900 mb-4">Billing History</h2>
                    {invoices.length > 0 ? (
                        <div className="space-y-3">
                            {invoices.map((invoice) => (
                                <InvoiceRow key={invoice.id} invoice={invoice} />
                            ))}
                        </div>
                    ) : (
                        <div className="text-center py-8">
                            <FileText className="w-12 h-12 text-gray-600 mx-auto mb-3" />
                            <p className="text-gray-400">No invoices yet</p>
                        </div>
                    )}
                </div>

                {/* Payment Methods Notice */}
                <div className="mt-6 p-4 bg-blue-500/10 border border-blue-500/30 rounded-lg flex items-start gap-3">
                    <AlertCircle className="w-5 h-5 text-blue-400 flex-shrink-0 mt-0.5" />
                    <div>
                        <p className="text-blue-400 font-medium">Secure Payments by Stripe</p>
                        <p className="text-blue-300/70 text-sm">
                            We use Stripe to process all payments securely. Your card details are never stored on our servers.
                        </p>
                    </div>
                </div>
            </div>
        </div>
    );
}
