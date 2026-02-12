import { Link } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';

export default function PrivacyPolicyPage() {
    return (
        <div className="min-h-screen bg-gray-900 py-12 px-6">
            <div className="max-w-4xl mx-auto">
                {/* Back Link */}
                <Link
                    to="/"
                    className="inline-flex items-center gap-2 text-gray-400 hover:text-white transition-colors mb-8"
                >
                    <ArrowLeft className="w-4 h-4" />
                    Back to Home
                </Link>

                <div className="bg-gray-800/50 border border-gray-700 rounded-2xl p-8 md:p-12">
                    <h1 className="text-3xl font-bold text-white mb-2">Privacy Policy</h1>
                    <p className="text-gray-400 mb-8">Last updated: February 6, 2026</p>

                    <div className="prose prose-invert prose-gray max-w-none">
                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">1. Introduction</h2>
                            <p className="text-gray-400 leading-relaxed">
                                AITutor ("we," "our," or "us") is committed to protecting your privacy. This Privacy Policy
                                explains how we collect, use, disclose, and safeguard your information when you use our
                                AI-powered educational platform.
                            </p>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">2. Information We Collect</h2>

                            <h3 className="text-lg font-medium text-white mt-4 mb-2">Personal Information</h3>
                            <p className="text-gray-400 leading-relaxed mb-3">We may collect personal information that you provide directly:</p>
                            <ul className="list-disc list-inside text-gray-400 space-y-2 mb-4">
                                <li>Name and email address</li>
                                <li>Account credentials</li>
                                <li>Payment information (processed securely by Stripe)</li>
                                <li>Profile information</li>
                                <li>Communication preferences</li>
                            </ul>

                            <h3 className="text-lg font-medium text-white mt-4 mb-2">Usage Information</h3>
                            <p className="text-gray-400 leading-relaxed mb-3">We automatically collect certain information when you use our Service:</p>
                            <ul className="list-disc list-inside text-gray-400 space-y-2 mb-4">
                                <li>Device and browser information</li>
                                <li>IP address and location data</li>
                                <li>Usage patterns and preferences</li>
                                <li>AI interaction data for service improvement</li>
                            </ul>

                            <h3 className="text-lg font-medium text-white mt-4 mb-2">Educational Content</h3>
                            <p className="text-gray-400 leading-relaxed">
                                Content you create, upload, or generate using our AI tools, including courses, materials,
                                and tutoring session data.
                            </p>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">3. How We Use Your Information</h2>
                            <p className="text-gray-400 leading-relaxed mb-3">We use collected information for:</p>
                            <ul className="list-disc list-inside text-gray-400 space-y-2">
                                <li>Providing and maintaining the Service</li>
                                <li>Processing transactions and sending related information</li>
                                <li>Sending administrative information (updates, security alerts)</li>
                                <li>Responding to inquiries and providing customer support</li>
                                <li>Analyzing usage to improve and optimize the Service</li>
                                <li>Training and improving our AI models (with anonymization)</li>
                                <li>Detecting and preventing fraud or security issues</li>
                                <li>Complying with legal obligations</li>
                            </ul>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">4. Data Sharing and Disclosure</h2>
                            <p className="text-gray-400 leading-relaxed mb-3">We may share your information with:</p>
                            <ul className="list-disc list-inside text-gray-400 space-y-2">
                                <li><strong className="text-white">Service Providers:</strong> Third parties who perform services on our behalf (payment processing, hosting, analytics)</li>
                                <li><strong className="text-white">Business Transfers:</strong> In connection with mergers, acquisitions, or asset sales</li>
                                <li><strong className="text-white">Legal Requirements:</strong> When required by law or to protect our rights</li>
                                <li><strong className="text-white">With Your Consent:</strong> When you have given explicit permission</li>
                            </ul>
                            <p className="text-gray-400 leading-relaxed mt-4">
                                <strong className="text-white">We do not sell your personal information to third parties.</strong>
                            </p>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">5. Data Security</h2>
                            <p className="text-gray-400 leading-relaxed">
                                We implement appropriate technical and organizational measures to protect your personal
                                information, including:
                            </p>
                            <ul className="list-disc list-inside text-gray-400 space-y-2 mt-3">
                                <li>Encryption of data in transit and at rest</li>
                                <li>Regular security assessments and audits</li>
                                <li>Access controls and authentication measures</li>
                                <li>Employee training on data protection</li>
                                <li>Incident response procedures</li>
                            </ul>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">6. Data Retention</h2>
                            <p className="text-gray-400 leading-relaxed">
                                We retain your personal information for as long as necessary to fulfill the purposes
                                outlined in this Privacy Policy, unless a longer retention period is required or
                                permitted by law. When you delete your account, we will delete or anonymize your
                                personal information within 30 days, except as required for legal compliance.
                            </p>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">7. Your Rights (GDPR/CCPA)</h2>
                            <p className="text-gray-400 leading-relaxed mb-3">Depending on your location, you may have the following rights:</p>
                            <ul className="list-disc list-inside text-gray-400 space-y-2">
                                <li><strong className="text-white">Access:</strong> Request a copy of your personal data</li>
                                <li><strong className="text-white">Rectification:</strong> Correct inaccurate personal data</li>
                                <li><strong className="text-white">Erasure:</strong> Request deletion of your personal data</li>
                                <li><strong className="text-white">Portability:</strong> Receive your data in a portable format</li>
                                <li><strong className="text-white">Objection:</strong> Object to processing of your personal data</li>
                                <li><strong className="text-white">Restriction:</strong> Request restricted processing of your data</li>
                                <li><strong className="text-white">Withdraw Consent:</strong> Withdraw consent at any time</li>
                            </ul>
                            <p className="text-gray-400 leading-relaxed mt-4">
                                To exercise these rights, please contact us at <a href="mailto:privacy@aitutor.com" className="text-indigo-400 hover:text-indigo-300">privacy@aitutor.com</a>.
                            </p>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">8. FERPA Compliance (Educational Records)</h2>
                            <p className="text-gray-400 leading-relaxed">
                                For educational institutions using our Service, we comply with the Family Educational
                                Rights and Privacy Act (FERPA). We act as a "school official" with a legitimate
                                educational interest and maintain student education records on behalf of schools under
                                their direct control. We do not use student data for advertising or marketing purposes.
                            </p>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">9. Children's Privacy</h2>
                            <p className="text-gray-400 leading-relaxed">
                                Our Service is not intended for children under 13. We do not knowingly collect personal
                                information from children under 13. If we learn we have collected such information,
                                we will take steps to delete it promptly. For educational use with students under 13,
                                parental or school consent is required.
                            </p>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">10. Cookies and Tracking</h2>
                            <p className="text-gray-400 leading-relaxed mb-3">We use cookies and similar technologies to:</p>
                            <ul className="list-disc list-inside text-gray-400 space-y-2">
                                <li>Maintain your session and preferences</li>
                                <li>Analyze usage patterns</li>
                                <li>Improve user experience</li>
                                <li>Provide personalized content</li>
                            </ul>
                            <p className="text-gray-400 leading-relaxed mt-3">
                                You can control cookies through your browser settings. Disabling cookies may affect
                                the functionality of the Service.
                            </p>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">11. International Data Transfers</h2>
                            <p className="text-gray-400 leading-relaxed">
                                Your information may be transferred to and processed in countries other than your own.
                                We ensure appropriate safeguards are in place to protect your data in compliance with
                                applicable data protection laws.
                            </p>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">12. Changes to This Policy</h2>
                            <p className="text-gray-400 leading-relaxed">
                                We may update this Privacy Policy from time to time. We will notify you of any changes
                                by posting the new Privacy Policy on this page and updating the "Last updated" date.
                                Material changes will be communicated via email or prominent notice.
                            </p>
                        </section>

                        <section className="mb-8">
                            <h2 className="text-xl font-semibold text-white mb-4">13. Contact Us</h2>
                            <p className="text-gray-400 leading-relaxed">
                                If you have any questions about this Privacy Policy, please contact us:
                            </p>
                            <div className="mt-4 text-gray-400">
                                <p>Email: <a href="mailto:privacy@aitutor.com" className="text-indigo-400 hover:text-indigo-300">privacy@aitutor.com</a></p>
                                <p>Data Protection Officer: <a href="mailto:dpo@aitutor.com" className="text-indigo-400 hover:text-indigo-300">dpo@aitutor.com</a></p>
                                <p>Address: 123 AI Boulevard, San Francisco, CA 94105</p>
                            </div>
                        </section>
                    </div>
                </div>
            </div>
        </div>
    );
}
