import { Link } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';

export default function TermsOfServicePage() {
    return (
        <div className="min-h-screen bg-gray-50 py-12 px-6">
            <div className="max-w-4xl mx-auto">
                {/* Back Link */}
                <Link
                    to="/"
                    className="inline-flex items-center gap-2 text-gray-400 hover:text-white transition-colors mb-8"
                >
                    <ArrowLeft className="w-4 h-4" />
                    Back to Home
                </Link>

                <div className="bg-white border border-gray-200 rounded-2xl p-8 md:p-12 shadow-sm">
                    <h1 className="text-3xl font-bold text-gray-900 mb-2">Terms of Service</h1>
                    <p className="text-gray-600 mb-8">Last updated: February 6, 2026</p>

                    <div className="prose prose-invert prose-gray max-w-none">
                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">1. Acceptance of Terms</h2>
                            <p className="text-gray-400 leading-relaxed">
                                By accessing or using AITutor ("the Service"), you agree to be bound by these Terms of Service
                                ("Terms"). If you disagree with any part of the terms, you may not access the Service.
                            </p>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">2. Description of Service</h2>
                            <p className="text-gray-400 leading-relaxed">
                                AITutor is an AI-powered educational platform that provides course generation, tutoring services,
                                and educational content creation tools. The Service includes AI-generated content, voice synthesis,
                                avatar generation, and related educational technology features.
                            </p>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">3. User Accounts</h2>
                            <div className="text-gray-400 leading-relaxed space-y-3">
                                <p>
                                    When you create an account with us, you must provide accurate, complete, and current information.
                                    Failure to do so constitutes a breach of the Terms.
                                </p>
                                <p>
                                    You are responsible for safeguarding the password that you use to access the Service and for
                                    any activities or actions under your password.
                                </p>
                                <p>
                                    You agree not to disclose your password to any third party. You must notify us immediately
                                    upon becoming aware of any breach of security or unauthorized use of your account.
                                </p>
                            </div>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">4. Subscriptions and Billing</h2>
                            <div className="text-gray-400 leading-relaxed space-y-3">
                                <p>
                                    Some parts of the Service are billed on a subscription basis. You will be billed in advance
                                    on a recurring and periodic basis (such as monthly or annually).
                                </p>
                                <p>
                                    At the end of each billing period, your subscription will automatically renew unless you
                                    cancel it or we cancel it.
                                </p>
                                <p>
                                    A valid payment method is required to process the payment for your subscription. You shall
                                    provide accurate and complete billing information.
                                </p>
                            </div>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">5. Content and Intellectual Property</h2>
                            <div className="text-gray-400 leading-relaxed space-y-3">
                                <p>
                                    <strong className="text-white">Your Content:</strong> You retain all rights to any content
                                    you submit, post, or display on or through the Service. By submitting content, you grant us
                                    a license to use, modify, and display such content as necessary to provide the Service.
                                </p>
                                <p>
                                    <strong className="text-white">AI-Generated Content:</strong> Content generated by our AI
                                    tools is provided for your use. You may use, modify, and distribute AI-generated content
                                    according to your subscription plan.
                                </p>
                                <p>
                                    <strong className="text-white">Our Content:</strong> The Service and its original content,
                                    features, and functionality are and will remain the exclusive property of AITutor and its licensors.
                                </p>
                            </div>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">6. Acceptable Use</h2>
                            <p className="text-gray-400 leading-relaxed mb-3">You agree not to use the Service to:</p>
                            <ul className="list-disc list-inside text-gray-400 space-y-2">
                                <li>Violate any applicable laws or regulations</li>
                                <li>Infringe upon the rights of others</li>
                                <li>Generate harmful, threatening, or harassing content</li>
                                <li>Attempt to bypass any security measures</li>
                                <li>Interfere with the proper functioning of the Service</li>
                                <li>Use the Service for any illegal or unauthorized purpose</li>
                                <li>Generate content that promotes violence, discrimination, or illegal activities</li>
                            </ul>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">7. Privacy</h2>
                            <p className="text-gray-400 leading-relaxed">
                                Your privacy is important to us. Please review our <Link to="/privacy" className="text-indigo-400 hover:text-indigo-300">Privacy Policy</Link> to
                                understand how we collect, use, and protect your personal information.
                            </p>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">8. Limitation of Liability</h2>
                            <p className="text-gray-400 leading-relaxed">
                                In no event shall AITutor, nor its directors, employees, partners, agents, suppliers, or
                                affiliates, be liable for any indirect, incidental, special, consequential, or punitive
                                damages, including without limitation, loss of profits, data, use, goodwill, or other
                                intangible losses, resulting from your access to or use of or inability to access or use the Service.
                            </p>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">9. Disclaimer of Warranties</h2>
                            <p className="text-gray-400 leading-relaxed">
                                The Service is provided on an "AS IS" and "AS AVAILABLE" basis. AITutor makes no warranties,
                                expressed or implied, and hereby disclaims all warranties including, without limitation,
                                implied warranties of merchantability, fitness for a particular purpose, and non-infringement.
                            </p>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">10. Termination</h2>
                            <p className="text-gray-400 leading-relaxed">
                                We may terminate or suspend your account immediately, without prior notice or liability,
                                for any reason whatsoever, including without limitation if you breach the Terms. Upon
                                termination, your right to use the Service will immediately cease.
                            </p>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">11. Changes to Terms</h2>
                            <p className="text-gray-400 leading-relaxed">
                                We reserve the right to modify or replace these Terms at any time. If a revision is material,
                                we will try to provide at least 30 days' notice prior to any new terms taking effect. What
                                constitutes a material change will be determined at our sole discretion.
                            </p>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">12. Contact Us</h2>
                            <p className="text-gray-400 leading-relaxed">
                                If you have any questions about these Terms, please contact us at:
                            </p>
                            <div className="mt-4 text-gray-400">
                                <p>Email: <a href="mailto:legal@aitutor.com" className="text-indigo-400 hover:text-indigo-300">legal@aitutor.com</a></p>
                                <p>Address: 123 AI Boulevard, San Francisco, CA 94105</p>
                            </div>
                        </section>
                    </div>
                </div>
            </div>
        </div>
    );
}
