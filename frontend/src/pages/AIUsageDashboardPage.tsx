import { useState, useEffect, useMemo } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
    Activity,
    DollarSign,
    Zap,
    AlertTriangle,
    CheckCircle,
    XCircle,
    TrendingUp,
    TrendingDown,
    Minus,
    Settings,
    RefreshCw,
    Bell,
    BellOff,
    Beaker,
    Server,
} from 'lucide-react';
import { useAuthStore } from '../stores/authStore';
import { aiApi, type AIUsageSummary, type AIServiceHealth, type AIConfig, type ABTestConfig } from '../services/api';

// Simple chart components (no external library needed)
interface BarProps {
    value: number;
    maxValue: number;
    label: string;
    color: string;
}

function ProgressBar({ value, maxValue, label, color }: BarProps) {
    const percentage = Math.min((value / maxValue) * 100, 100);
    const isWarning = percentage >= 80;
    const isDanger = percentage >= 95;

    return (
        <div className="mb-4">
            <div className="flex justify-between text-sm mb-1">
                <span className="text-gray-400">{label}</span>
                <span className={isDanger ? 'text-red-400' : isWarning ? 'text-amber-400' : 'text-gray-300'}>
                    {value.toLocaleString()} / {maxValue.toLocaleString()}
                </span>
            </div>
            <div className="h-3 bg-gray-700 rounded-full overflow-hidden">
                <div
                    className={`h-full rounded-full transition-all duration-500 ${isDanger ? 'bg-red-500' : isWarning ? 'bg-amber-500' : color
                        }`}
                    style={{ width: `${percentage}%` }}
                />
            </div>
            {isWarning && (
                <p className={`text-xs mt-1 ${isDanger ? 'text-red-400' : 'text-amber-400'}`}>
                    {isDanger ? '⚠️ Limit nearly reached!' : '⚠️ Approaching limit'}
                </p>
            )}
        </div>
    );
}

// Service Health Badge
function ServiceHealthBadge({ health }: { health: AIServiceHealth }) {
    const isHealthy = health.status === 'healthy';
    const isDegraded = health.status === 'degraded';

    return (
        <div
            className={`flex items-center gap-2 px-3 py-2 rounded-lg border ${isHealthy
                    ? 'bg-emerald-500/10 border-emerald-500/30'
                    : isDegraded
                        ? 'bg-amber-500/10 border-amber-500/30'
                        : 'bg-red-500/10 border-red-500/30'
                }`}
        >
            {isHealthy ? (
                <CheckCircle className="w-4 h-4 text-emerald-400" />
            ) : isDegraded ? (
                <AlertTriangle className="w-4 h-4 text-amber-400" />
            ) : (
                <XCircle className="w-4 h-4 text-red-400" />
            )}
            <div className="flex-1">
                <p className="text-sm font-medium text-gray-200 capitalize">{health.service}</p>
                <p className="text-xs text-gray-400">{health.response_time_ms?.toFixed(0)}ms</p>
            </div>
            {health.fallback_active && (
                <span className="text-xs bg-amber-500/20 text-amber-400 px-2 py-0.5 rounded">
                    Fallback Active
                </span>
            )}
        </div>
    );
}

// Cost Alert Component
function CostAlertPanel({
    currentCost,
    budget,
    alertThreshold,
    onUpdateThreshold,
    alertsEnabled,
    onToggleAlerts,
}: {
    currentCost: number;
    budget: number;
    alertThreshold: number;
    onUpdateThreshold: (threshold: number) => void;
    alertsEnabled: boolean;
    onToggleAlerts: () => void;
}) {
    const utilizationPercent = (currentCost / budget) * 100;
    const isOverThreshold = utilizationPercent >= alertThreshold;

    return (
        <div className="bg-gray-800/50 border border-gray-700 rounded-xl p-6">
            <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold text-white flex items-center gap-2">
                    <DollarSign className="w-5 h-5 text-emerald-400" />
                    Cost Alerts
                </h3>
                <button
                    onClick={onToggleAlerts}
                    className={`flex items-center gap-2 px-3 py-1.5 rounded-lg transition-colors ${alertsEnabled
                            ? 'bg-emerald-500/20 text-emerald-400 hover:bg-emerald-500/30'
                            : 'bg-gray-700 text-gray-400 hover:bg-gray-600'
                        }`}
                >
                    {alertsEnabled ? (
                        <>
                            <Bell className="w-4 h-4" /> Enabled
                        </>
                    ) : (
                        <>
                            <BellOff className="w-4 h-4" /> Disabled
                        </>
                    )}
                </button>
            </div>

            <div className="space-y-4">
                <div className="flex items-center justify-between">
                    <span className="text-gray-400">Monthly Budget</span>
                    <span className="text-xl font-bold text-white">${budget.toFixed(2)}</span>
                </div>

                <div className="flex items-center justify-between">
                    <span className="text-gray-400">Current Spend</span>
                    <span className={`text-xl font-bold ${isOverThreshold ? 'text-red-400' : 'text-emerald-400'}`}>
                        ${currentCost.toFixed(2)}
                    </span>
                </div>

                <ProgressBar
                    value={currentCost}
                    maxValue={budget}
                    label="Budget Utilization"
                    color="bg-emerald-500"
                />

                <div className="mt-4">
                    <label className="block text-sm text-gray-400 mb-2">Alert Threshold</label>
                    <div className="flex items-center gap-3">
                        <input
                            type="range"
                            min="50"
                            max="100"
                            step="5"
                            value={alertThreshold}
                            onChange={(e) => onUpdateThreshold(Number(e.target.value))}
                            className="flex-1 h-2 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-indigo-500"
                        />
                        <span className="text-white font-medium w-12 text-right">{alertThreshold}%</span>
                    </div>
                    <p className="text-xs text-gray-500 mt-2">
                        Alert when usage exceeds {alertThreshold}% of budget
                    </p>
                </div>

                {isOverThreshold && alertsEnabled && (
                    <div className="mt-4 p-3 bg-red-500/10 border border-red-500/30 rounded-lg">
                        <div className="flex items-center gap-2 text-red-400">
                            <AlertTriangle className="w-4 h-4" />
                            <span className="text-sm font-medium">Alert: Budget threshold exceeded!</span>
                        </div>
                        <p className="text-xs text-red-400/80 mt-1">
                            Current usage is at {utilizationPercent.toFixed(1)}% of your monthly budget.
                        </p>
                    </div>
                )}
            </div>
        </div>
    );
}

// A/B Testing Panel
function ABTestingPanel({
    activeTests,
    onCreateTest,
    onEndTest,
}: {
    activeTests: ABTestConfig[];
    onCreateTest: (test: Omit<ABTestConfig, 'id' | 'created_at' | 'results'>) => void;
    onEndTest: (testId: string) => void;
}) {
    const [showNewTest, setShowNewTest] = useState(false);
    const [newTest, setNewTest] = useState({
        name: '',
        service: 'gemini' as const,
        variant_a: { model: 'gemini-2.0-flash', temperature: 0.7 },
        variant_b: { model: 'gemini-2.0-flash-exp', temperature: 0.8 },
        traffic_split: 50,
    });

    const handleCreateTest = () => {
        onCreateTest({
            name: newTest.name,
            service: newTest.service,
            variant_a: newTest.variant_a,
            variant_b: newTest.variant_b,
            traffic_split: newTest.traffic_split,
            status: 'active',
        });
        setShowNewTest(false);
        setNewTest({
            name: '',
            service: 'gemini',
            variant_a: { model: 'gemini-2.0-flash', temperature: 0.7 },
            variant_b: { model: 'gemini-2.0-flash-exp', temperature: 0.8 },
            traffic_split: 50,
        });
    };

    return (
        <div className="bg-gray-800/50 border border-gray-700 rounded-xl p-6">
            <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold text-white flex items-center gap-2">
                    <Beaker className="w-5 h-5 text-purple-400" />
                    A/B Model Testing
                </h3>
                <button
                    onClick={() => setShowNewTest(!showNewTest)}
                    className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-purple-500/20 text-purple-400 hover:bg-purple-500/30 transition-colors"
                >
                    {showNewTest ? 'Cancel' : '+ New Test'}
                </button>
            </div>

            {showNewTest && (
                <div className="mb-6 p-4 bg-gray-900/50 rounded-lg border border-gray-600 space-y-4">
                    <div>
                        <label className="block text-sm text-gray-400 mb-1">Test Name</label>
                        <input
                            type="text"
                            value={newTest.name}
                            onChange={(e) => setNewTest({ ...newTest, name: e.target.value })}
                            placeholder="e.g., Flash vs Flash-Exp Comparison"
                            className="w-full px-3 py-2 bg-gray-800 border border-gray-600 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:border-purple-500"
                        />
                    </div>

                    <div className="grid grid-cols-2 gap-4">
                        <div>
                            <label className="block text-sm text-gray-400 mb-1">Variant A (Control)</label>
                            <select
                                value={newTest.variant_a.model}
                                onChange={(e) =>
                                    setNewTest({
                                        ...newTest,
                                        variant_a: { ...newTest.variant_a, model: e.target.value },
                                    })
                                }
                                className="w-full px-3 py-2 bg-gray-800 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-purple-500"
                            >
                                <option value="gemini-2.0-flash">gemini-2.0-flash</option>
                                <option value="gemini-2.0-flash-exp">gemini-2.0-flash-exp</option>
                                <option value="gemini-1.5-pro">gemini-1.5-pro</option>
                            </select>
                        </div>
                        <div>
                            <label className="block text-sm text-gray-400 mb-1">Variant B (Test)</label>
                            <select
                                value={newTest.variant_b.model}
                                onChange={(e) =>
                                    setNewTest({
                                        ...newTest,
                                        variant_b: { ...newTest.variant_b, model: e.target.value },
                                    })
                                }
                                className="w-full px-3 py-2 bg-gray-800 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-purple-500"
                            >
                                <option value="gemini-2.0-flash">gemini-2.0-flash</option>
                                <option value="gemini-2.0-flash-exp">gemini-2.0-flash-exp</option>
                                <option value="gemini-1.5-pro">gemini-1.5-pro</option>
                            </select>
                        </div>
                    </div>

                    <div>
                        <label className="block text-sm text-gray-400 mb-1">
                            Traffic Split: {newTest.traffic_split}% / {100 - newTest.traffic_split}%
                        </label>
                        <input
                            type="range"
                            min="10"
                            max="90"
                            step="10"
                            value={newTest.traffic_split}
                            onChange={(e) => setNewTest({ ...newTest, traffic_split: Number(e.target.value) })}
                            className="w-full h-2 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-purple-500"
                        />
                    </div>

                    <button
                        onClick={handleCreateTest}
                        disabled={!newTest.name}
                        className="w-full py-2 bg-purple-600 hover:bg-purple-700 disabled:bg-gray-600 disabled:cursor-not-allowed text-white rounded-lg transition-colors"
                    >
                        Start A/B Test
                    </button>
                </div>
            )}

            <div className="space-y-3">
                {activeTests.length === 0 ? (
                    <p className="text-gray-500 text-center py-4">No active A/B tests</p>
                ) : (
                    activeTests.map((test) => (
                        <div
                            key={test.id}
                            className="p-4 bg-gray-900/50 rounded-lg border border-gray-600"
                        >
                            <div className="flex items-center justify-between mb-2">
                                <span className="font-medium text-white">{test.name}</span>
                                <span
                                    className={`text-xs px-2 py-0.5 rounded ${test.status === 'active'
                                            ? 'bg-emerald-500/20 text-emerald-400'
                                            : 'bg-gray-600 text-gray-400'
                                        }`}
                                >
                                    {test.status}
                                </span>
                            </div>
                            <div className="grid grid-cols-2 gap-4 text-sm mb-3">
                                <div className="p-2 bg-blue-500/10 rounded">
                                    <p className="text-blue-400 text-xs">Variant A</p>
                                    <p className="text-gray-300">{test.variant_a.model}</p>
                                    {test.results && (
                                        <p className="text-gray-400 text-xs mt-1">
                                            {test.results.variant_a_requests} requests | {test.results.variant_a_avg_latency?.toFixed(0)}ms avg
                                        </p>
                                    )}
                                </div>
                                <div className="p-2 bg-purple-500/10 rounded">
                                    <p className="text-purple-400 text-xs">Variant B</p>
                                    <p className="text-gray-300">{test.variant_b.model}</p>
                                    {test.results && (
                                        <p className="text-gray-400 text-xs mt-1">
                                            {test.results.variant_b_requests} requests | {test.results.variant_b_avg_latency?.toFixed(0)}ms avg
                                        </p>
                                    )}
                                </div>
                            </div>
                            {test.status === 'active' && (
                                <button
                                    onClick={() => onEndTest(test.id)}
                                    className="w-full py-1.5 text-sm bg-red-500/20 text-red-400 hover:bg-red-500/30 rounded-lg transition-colors"
                                >
                                    End Test
                                </button>
                            )}
                        </div>
                    ))
                )}
            </div>
        </div>
    );
}

// Main Dashboard Component
export default function AIUsageDashboardPage() {
    const { user } = useAuthStore();
    const queryClient = useQueryClient();
    const [alertThreshold, setAlertThreshold] = useState(80);
    const [alertsEnabled, setAlertsEnabled] = useState(true);

    // Fetch AI usage summary
    const { data: usageSummary, isLoading: usageLoading, refetch: refetchUsage } = useQuery<AIUsageSummary>({
        queryKey: ['ai-usage-summary'],
        queryFn: () => aiApi.getUsageSummary('current_month'),
        refetchInterval: 60000, // Refresh every minute
    });

    // Fetch AI config
    const { data: aiConfig } = useQuery<AIConfig>({
        queryKey: ['ai-config'],
        queryFn: () => aiApi.getConfig(),
    });

    // Fetch service health
    const { data: serviceHealth, refetch: refetchHealth } = useQuery<AIServiceHealth[]>({
        queryKey: ['ai-service-health'],
        queryFn: () => aiApi.getServiceHealth(),
        refetchInterval: 30000, // Refresh every 30 seconds
    });

    // Fetch A/B tests
    const { data: abTests = [] } = useQuery<ABTestConfig[]>({
        queryKey: ['ab-tests'],
        queryFn: () => aiApi.getABTests(),
    });

    // Create A/B test mutation
    const createTestMutation = useMutation({
        mutationFn: (test: Omit<ABTestConfig, 'id' | 'created_at' | 'results'>) =>
            aiApi.createABTest(test),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['ab-tests'] });
        },
    });

    // End A/B test mutation
    const endTestMutation = useMutation({
        mutationFn: (testId: string) => aiApi.endABTest(testId),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['ab-tests'] });
        },
    });

    // Calculate trend direction
    const getTrendIcon = (trend: string | undefined) => {
        if (trend === 'increasing') return <TrendingUp className="w-4 h-4 text-red-400" />;
        if (trend === 'decreasing') return <TrendingDown className="w-4 h-4 text-emerald-400" />;
        return <Minus className="w-4 h-4 text-gray-400" />;
    };

    // Service breakdown for display
    const serviceBreakdown = useMemo(() => {
        if (!usageSummary?.service_breakdown) return [];
        return Object.entries(usageSummary.service_breakdown).map(([name, data]) => ({
            name,
            ...data,
        }));
    }, [usageSummary]);

    if (usageLoading) {
        return (
            <div className="min-h-screen bg-gray-900 flex items-center justify-center">
                <div className="flex items-center gap-3 text-gray-400">
                    <RefreshCw className="w-6 h-6 animate-spin" />
                    <span>Loading AI usage data...</span>
                </div>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-gray-900 p-6">
            <div className="max-w-7xl mx-auto">
                {/* Header */}
                <div className="flex items-center justify-between mb-8">
                    <div>
                        <h1 className="text-2xl font-bold text-white">AI Usage Dashboard</h1>
                        <p className="text-gray-400">
                            Monitor AI service usage, costs, and performance
                        </p>
                    </div>
                    <div className="flex items-center gap-3">
                        <button
                            onClick={() => {
                                refetchUsage();
                                refetchHealth();
                            }}
                            className="flex items-center gap-2 px-4 py-2 bg-gray-800 hover:bg-gray-700 text-white rounded-lg transition-colors"
                        >
                            <RefreshCw className="w-4 h-4" />
                            Refresh
                        </button>
                        <button className="flex items-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg transition-colors">
                            <Settings className="w-4 h-4" />
                            AI Settings
                        </button>
                    </div>
                </div>

                {/* Stats Cards */}
                <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
                    <div className="bg-gradient-to-br from-blue-600/20 to-blue-800/20 border border-blue-500/30 rounded-xl p-5">
                        <div className="flex items-center justify-between mb-2">
                            <Activity className="w-8 h-8 text-blue-400" />
                            {getTrendIcon(usageSummary?.trends?.calls)}
                        </div>
                        <p className="text-3xl font-bold text-white">
                            {usageSummary?.total_ai_calls?.toLocaleString() ?? 0}
                        </p>
                        <p className="text-sm text-blue-300">Total AI Calls</p>
                    </div>

                    <div className="bg-gradient-to-br from-purple-600/20 to-purple-800/20 border border-purple-500/30 rounded-xl p-5">
                        <div className="flex items-center justify-between mb-2">
                            <Zap className="w-8 h-8 text-purple-400" />
                            {getTrendIcon(usageSummary?.trends?.tokens)}
                        </div>
                        <p className="text-3xl font-bold text-white">
                            {((usageSummary?.total_tokens_used ?? 0) / 1000).toFixed(1)}K
                        </p>
                        <p className="text-sm text-purple-300">Tokens Used</p>
                    </div>

                    <div className="bg-gradient-to-br from-emerald-600/20 to-emerald-800/20 border border-emerald-500/30 rounded-xl p-5">
                        <div className="flex items-center justify-between mb-2">
                            <DollarSign className="w-8 h-8 text-emerald-400" />
                            {getTrendIcon(usageSummary?.trends?.cost)}
                        </div>
                        <p className="text-3xl font-bold text-white">
                            ${(usageSummary?.total_cost ?? 0).toFixed(2)}
                        </p>
                        <p className="text-sm text-emerald-300">Total Cost</p>
                    </div>

                    <div className="bg-gradient-to-br from-amber-600/20 to-amber-800/20 border border-amber-500/30 rounded-xl p-5">
                        <div className="flex items-center justify-between mb-2">
                            <Server className="w-8 h-8 text-amber-400" />
                        </div>
                        <p className="text-3xl font-bold text-white">
                            {serviceHealth?.filter((s) => s.status === 'healthy').length ?? 0}/
                            {serviceHealth?.length ?? 0}
                        </p>
                        <p className="text-sm text-amber-300">Services Healthy</p>
                    </div>
                </div>

                {/* Main Content Grid */}
                <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                    {/* Left Column - Usage & Service Breakdown */}
                    <div className="lg:col-span-2 space-y-6">
                        {/* Service Usage Breakdown */}
                        <div className="bg-gray-800/50 border border-gray-700 rounded-xl p-6">
                            <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
                                <Activity className="w-5 h-5 text-blue-400" />
                                Service Breakdown
                            </h3>
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                {serviceBreakdown.map((service) => (
                                    <div
                                        key={service.name}
                                        className="p-4 bg-gray-900/50 rounded-lg border border-gray-600"
                                    >
                                        <div className="flex items-center justify-between mb-2">
                                            <span className="font-medium text-white capitalize">{service.name}</span>
                                            <span className="text-sm text-gray-400">{service.calls} calls</span>
                                        </div>
                                        <div className="flex items-center justify-between text-sm">
                                            <span className="text-gray-500">Cost</span>
                                            <span className="text-emerald-400">${service.cost?.toFixed(3)}</span>
                                        </div>
                                        {service.tokens && (
                                            <div className="flex items-center justify-between text-sm mt-1">
                                                <span className="text-gray-500">Tokens</span>
                                                <span className="text-purple-400">{service.tokens?.toLocaleString()}</span>
                                            </div>
                                        )}
                                    </div>
                                ))}
                            </div>
                        </div>

                        {/* Service Health */}
                        <div className="bg-gray-800/50 border border-gray-700 rounded-xl p-6">
                            <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
                                <Server className="w-5 h-5 text-emerald-400" />
                                Service Health & Fallbacks
                            </h3>
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                                {serviceHealth?.map((health) => (
                                    <ServiceHealthBadge key={health.service} health={health} />
                                ))}
                            </div>
                            {serviceHealth?.some((s) => s.fallback_active) && (
                                <div className="mt-4 p-3 bg-amber-500/10 border border-amber-500/30 rounded-lg">
                                    <div className="flex items-center gap-2 text-amber-400">
                                        <AlertTriangle className="w-4 h-4" />
                                        <span className="text-sm">
                                            Some services are using fallback providers. Check primary service status.
                                        </span>
                                    </div>
                                </div>
                            )}
                        </div>

                        {/* Rate Limits */}
                        <div className="bg-gray-800/50 border border-gray-700 rounded-xl p-6">
                            <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
                                <Zap className="w-5 h-5 text-amber-400" />
                                Rate Limits
                            </h3>
                            <ProgressBar
                                value={usageSummary?.total_ai_calls ?? 0}
                                maxValue={aiConfig?.max_ai_calls_per_hour ?? 100}
                                label="AI Calls (per hour)"
                                color="bg-blue-500"
                            />
                            <ProgressBar
                                value={usageSummary?.total_tokens_used ?? 0}
                                maxValue={aiConfig?.max_tokens_per_month ?? 1000000}
                                label="Tokens (per month)"
                                color="bg-purple-500"
                            />
                            <ProgressBar
                                value={usageSummary?.avatar_generations ?? 0}
                                maxValue={aiConfig?.max_avatar_generations_per_day ?? 10}
                                label="Avatar Generations (per day)"
                                color="bg-amber-500"
                            />
                        </div>
                    </div>

                    {/* Right Column - Alerts & A/B Testing */}
                    <div className="space-y-6">
                        {/* Cost Alerts */}
                        <CostAlertPanel
                            currentCost={usageSummary?.total_cost ?? 0}
                            budget={aiConfig?.monthly_ai_budget ?? 100}
                            alertThreshold={alertThreshold}
                            onUpdateThreshold={setAlertThreshold}
                            alertsEnabled={alertsEnabled}
                            onToggleAlerts={() => setAlertsEnabled(!alertsEnabled)}
                        />

                        {/* A/B Testing */}
                        <ABTestingPanel
                            activeTests={abTests}
                            onCreateTest={(test) => createTestMutation.mutate(test)}
                            onEndTest={(testId) => endTestMutation.mutate(testId)}
                        />
                    </div>
                </div>
            </div>
        </div>
    );
}
