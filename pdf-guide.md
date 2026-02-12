---
title: "MomTeach AI Platform - Complete UI Navigation Guide"
author: "MomTeach Development Team"
date: "February 12, 2026"
geometry: margin=1in
fontsize: 11pt
---

\newpage

# Executive Summary

The MomTeach AI Platform is a comprehensive multi-tenant SaaS application designed to transform education through AI-powered tutoring. This document provides a complete end-to-end navigation guide showcasing all user interfaces, features, and workflows.

## Platform Overview

- **Purpose**: AI-powered interactive tutoring platform for K-12 education
- **Architecture**: Multi-tenant SaaS with serverless backend
- **Key Technologies**: React, TypeScript, FastAPI, AWS, Stripe
- **Security**: SOC 2 Type II, GDPR, COPPA, FERPA compliant

## User Roles

1. **User/Teacher**: Create courses, conduct tutoring sessions
2. **Admin**: Manage users, monitor AI usage, handle billing
3. **Superadmin**: Platform-wide administration, AWS credentials

\newpage

# 1. Landing Page

**URL**: `/`  
**Access**: Public  
**Purpose**: Marketing and user acquisition

![Landing Page](screenshots/01-landing-page.png)

## Key Features

### Hero Section
- **Headline**: "Transform Education with AI-Powered Tutoring"
- **Value Proposition**: Create engaging courses, deploy photorealistic AI tutors
- **CTAs**: "Start Free Trial" and "Watch Demo" buttons
- **Trust Badges**: GDPR, COPPA, FERPA, SOC 2 Type II compliance

### Features Showcase
Six key features presented in card format:

1. **AI-Powered Course Generation**: Create comprehensive courses in minutes
2. **Photorealistic Avatars**: Engage students with lifelike AI tutors
3. **Multi-Tenant Architecture**: Secure, isolated environments
4. **Enterprise Security**: GDPR, COPPA, FERPA compliant with SOC 2
5. **Real-Time Tutoring**: Live video and audio sessions with AI
6. **Curriculum Aligned**: Content aligned with Common Core standards

### Social Proof
- Customer testimonials with 5-star ratings
- Quotes from educators at various institutions
- "Trusted by educators worldwide" messaging

### Pricing Tiers
- **Starter**: $29/month - Up to 5 users, 1,000 AI calls, 5 avatars
- **Professional**: $99/month - Up to 25 users, 5,000 AI calls, 20 avatars (Most Popular)
- **Enterprise**: $299/month - Unlimited users, unlimited AI calls, 100 avatars

\newpage

# 2. Login Page

**URL**: `/login`  
**Access**: Public  
**Purpose**: User authentication

![Login Page](screenshots/02-login-page.png)

## Features

- **Email/Password Authentication**: Standard login form
- **Remember Me**: Persistent session option
- **Forgot Password**: Password recovery link
- **Register Link**: New user registration
- **Form Validation**: Real-time input validation
- **Error Handling**: Clear error messages for failed login attempts

## Security Features

- JWT token-based authentication
- Token expiry validation
- Automatic logout on token expiration
- CSRF protection
- Secure password requirements (min 8 characters)

## User Flow

1. Enter email and password
2. Click "Sign In" button
3. System validates credentials
4. On success: Redirect to dashboard
5. On failure: Display error message

\newpage

# 3. Dashboard

**URL**: `/dashboard`  
**Access**: All authenticated users  
**Purpose**: Main hub for user activity

![Dashboard](screenshots/03-dashboard.png)

## Layout Components

### Header
- **Tenant Badge**: Shows current organization name
- **Role Badge**: Displays user role (User, Teacher, Admin, Superadmin)
- **Quota Chip**: Shows remaining credits (245/500)
- **Notification Bell**: Alerts and updates
- **User Menu**: Profile and logout options

### Sidebar Navigation
- Dashboard (current)
- AI Usage (admin only)
- Users (admin only)
- Account (admin only)
- Super Admin (superadmin only)
- Settings
- Billing (admin only)
- Help

### Main Content

#### Welcome Section
- Personalized greeting with user name
- Current date and time

#### Quick Stats Cards
1. **Total Courses**: 12 courses
2. **Active Students**: 156 students
3. **Sessions This Month**: 89 sessions
4. **AI Credits Used**: 245/500 (49%)

#### Recent Activity Feed
- Course creation events
- Tutoring session completions
- User additions
- System notifications

#### Quick Actions
- Create New Course
- Start Tutoring Session
- View Reports
- Manage Users (admin only)

\newpage

# 4. Course Creation

**URL**: `/courses/new`  
**Access**: All authenticated users  
**Purpose**: Create new courses with AI assistance

![Course Creation](screenshots/04-course-creation.png)

## Form Fields

### Basic Information
- **Course Title**: Required text field
- **Description**: Optional textarea
- **Subject**: Dropdown (Mathematics, Science, English, History, etc.)
- **Grade Level**: Dropdown (K-12 grades)

### AI Generation Options
- **Content Outline**: Structured course outline
- **Learning Objectives**: Auto-generated objectives
- **Assessment Questions**: AI-generated quizzes
- **Lesson Plans**: Detailed lesson structure

### Advanced Options
- **Difficulty Level**: Beginner, Intermediate, Advanced
- **Duration**: Estimated course length
- **Prerequisites**: Required prior knowledge
- **Standards Alignment**: Common Core, State standards

## Workflow

1. **Enter Course Details**: Fill in title, subject, grade level
2. **Click "Generate with AI"**: System estimates cost (e.g., 50 credits)
3. **Confirm Generation**: Review cost and confirm
4. **AI Processing**: Gemini generates course content (30-60 seconds)
5. **Review Content**: Edit and customize generated content
6. **Save or Publish**: Save as draft or publish immediately

## Cost Estimation

- Basic course outline: 10 credits
- Full course with lessons: 50 credits
- Course with assessments: 75 credits
- Premium course package: 100 credits

\newpage

# 5. Tutorial Page

**URL**: `/tutorial`  
**Access**: All authenticated users  
**Purpose**: Interactive AI tutoring sessions

![Tutorial Page](screenshots/05-tutorial-page.png)

## Interface Components

### Course Selection
- Dropdown menu with available courses
- Filter by subject and grade level
- Recently accessed courses

### Video Interface
- **AI Avatar Display**: Photorealistic avatar video
- **Student Video**: Optional webcam feed
- **Screen Sharing**: Share content with AI tutor
- **Recording Controls**: Record session for review

### Audio Controls
- Microphone on/off
- Speaker volume
- Audio quality indicator
- Background noise suppression

### Chat Interface
- **Text Input**: Type questions to AI tutor
- **Message History**: Scrollable conversation log
- **Quick Responses**: Pre-defined question buttons
- **File Sharing**: Upload documents for discussion

### Session Controls
- **Start Session**: Initialize tutoring session
- **Pause**: Temporarily pause session
- **End Session**: Complete and save session
- **Emergency Stop**: Immediate session termination

## Technology Stack

- **LiveKit**: Real-time video/audio communication
- **Gemini 2.0 Flash**: AI conversation and reasoning
- **Deepgram Nova-2**: Speech-to-text transcription
- **Cartesia**: Text-to-speech synthesis
- **Hedra**: Avatar video generation

## Session Flow

1. Select course from dropdown
2. Click "Start Session"
3. System generates LiveKit token
4. Establishes WebRTC connection
5. AI avatar appears and greets student
6. Student asks questions via voice or text
7. AI responds with voice and avatar animation
8. Session continues until student ends
9. Session summary and recording saved

\newpage

# 6. AI Usage Dashboard

**URL**: `/ai-usage`  
**Access**: Admin, Superadmin  
**Purpose**: Monitor AI service usage and costs

![AI Usage Dashboard](screenshots/06-ai-usage-dashboard.png)

## Key Metrics

### Overview Cards
1. **Total AI Calls**: 1,247 calls this month
2. **Total Tokens**: 456,789 tokens processed
3. **Total Cost**: $127.45 spent
4. **Avatar Generations**: 23 videos created

### Budget Utilization
- **Current Usage**: 63.7% of monthly budget
- **Monthly Budget**: $200.00
- **Remaining**: $72.55
- **Projected End-of-Month**: $185.30

### Service Breakdown

#### Gemini (AI Conversation)
- Calls: 856
- Cost: $85.60
- Tokens: 345,678
- Average cost per call: $0.10

#### Deepgram (Speech-to-Text)
- Calls: 234
- Cost: $23.40
- Tokens: 67,890
- Average cost per call: $0.10

#### Cartesia (Text-to-Speech)
- Calls: 134
- Cost: $13.40
- Tokens: 34,567
- Average cost per call: $0.10

#### Hedra (Avatar Generation)
- Calls: 23
- Cost: $5.05
- Videos: 23
- Average cost per video: $0.22

## Service Health Status

### Real-Time Monitoring
- **Gemini**: Healthy (234ms response time)
- **Deepgram**: Healthy (156ms response time)
- **Cartesia**: Degraded (567ms response time)
- **Hedra**: Healthy (345ms response time)

### Rate Limiting
- **Rate Limit Hits**: 3 this month
- **Max Calls/Hour**: 100
- **Current Rate**: 42 calls/hour

## Usage Trends

- **Calls Trend**: Increasing ↑
- **Tokens Trend**: Increasing ↑
- **Cost Trend**: Stable →

## Actions Available

- **Configure AI Settings**: Adjust models and parameters
- **Set Cost Alerts**: Receive notifications at thresholds
- **View Detailed Logs**: Audit trail of all AI calls
- **Export Report**: Download usage data as CSV

\newpage

# 7. User Management

**URL**: `/users`  
**Access**: Admin, Superadmin  
**Purpose**: Manage tenant users

![User Management](screenshots/07-user-management.png)

## User Statistics

### Overview Cards
- **Total Users**: 15 users
- **Active Users**: 13 users
- **Teachers**: 10 users
- **Admins**: 2 users

## User List

### Table Columns
- **Name**: Full name with avatar
- **Email**: User email address
- **Role**: User, Teacher, Admin
- **Status**: Active/Inactive indicator
- **Created**: Account creation date
- **Actions**: Edit, Delete buttons

### Sample Users
1. **Sarah Johnson** - teacher1@momteach.com - Teacher - Active
2. **Michael Chen** - teacher2@momteach.com - Teacher - Active
3. **Admin User** - admin@momteach.com - Admin - Active

## User Actions

### Add New User
1. Click "Add User" button
2. Fill in user details:
   - Email (required)
   - Full Name (required)
   - Role (User, Teacher, Admin)
   - Password (auto-generated or custom)
3. Click "Create User"
4. System sends invitation email

### Edit User
1. Click edit icon on user row
2. Modify user details
3. Change role if needed
4. Update status (active/inactive)
5. Click "Save Changes"

### Delete User
1. Click delete icon on user row
2. Confirm deletion in modal
3. System archives user data
4. User loses access immediately

## Search and Filters

- **Search**: Filter by name or email
- **Role Filter**: Show only specific roles
- **Status Filter**: Active or inactive users
- **Sort**: By name, email, created date

## Audit Logging

All user management actions are logged:
- User created by [admin] at [timestamp]
- User role changed from [old] to [new]
- User deleted by [admin] at [timestamp]

\newpage

# 8. Tenant Management

**URL**: `/tenant`  
**Access**: Admin, Superadmin  
**Purpose**: Manage organization settings

![Tenant Management](screenshots/08-tenant-management.png)

## Tenant Information

### Organization Details
- **Organization Name**: MomTeach Academy
- **Domain**: momteach.com
- **Tenant ID**: 123e4567-e89b-12d3-a456-426614174001
- **Status**: Active
- **Created**: January 5, 2024

### Subscription Details
- **Plan**: Professional
- **Billing Cycle**: Monthly
- **Next Billing Date**: March 1, 2026
- **Payment Method**: Visa ending in 4242

## Settings Configuration

### General Settings
- **Organization Name**: Editable text field
- **Domain**: Custom domain configuration
- **Timezone**: Dropdown selector
- **Language**: Default language for users

### Feature Toggles
- ☑ AI Course Generation
- ☑ Avatar Tutoring
- ☑ Real-time Sessions
- ☑ Advanced Analytics
- ☐ White-label Branding (Enterprise only)
- ☐ Custom Integrations (Enterprise only)

### Usage Limits
- **Max Users**: 25 (Professional plan)
- **Max AI Calls/Month**: 5,000
- **Max Avatars**: 20
- **Storage Limit**: 100 GB

### Security Settings
- **Two-Factor Authentication**: Required for admins
- **Session Timeout**: 30 minutes
- **Password Policy**: Strong (min 8 chars, special chars)
- **IP Whitelist**: Optional IP restrictions

## Actions Available

- **Update Settings**: Save configuration changes
- **Upgrade Plan**: Move to higher tier
- **Downgrade Plan**: Move to lower tier
- **Cancel Subscription**: Deactivate account
- **Export Data**: Download all tenant data

\newpage

# 9. Billing Page

**URL**: `/billing`  
**Access**: Admin, Superadmin  
**Purpose**: Manage subscription and payments

![Billing Page](screenshots/09-billing-page.png)

## Current Subscription

### Plan Details
- **Plan Name**: Professional
- **Price**: $99/month
- **Billing Cycle**: Monthly
- **Next Billing Date**: March 1, 2026
- **Auto-Renewal**: Enabled

### Plan Features
- Up to 25 users
- 5,000 AI calls/month
- 20 avatars
- Priority support
- API access

## Payment Method

### Card on File
- **Type**: Visa
- **Last 4 Digits**: 4242
- **Expiry**: 12/2027
- **Billing Address**: 123 Main St, San Francisco, CA 94102

### Actions
- Update Payment Method
- Add Backup Payment Method
- Remove Payment Method

## Billing History

### Recent Invoices
1. **February 2026** - $99.00 - Paid - Download PDF
2. **January 2026** - $99.00 - Paid - Download PDF
3. **December 2025** - $99.00 - Paid - Download PDF

### Usage-Based Charges
- **AI Overages**: $0.00 (within limits)
- **Storage Overages**: $0.00 (within limits)
- **Additional Users**: $0.00 (within limits)

## Upcoming Invoice

### Estimated Charges (March 2026)
- Professional Plan: $99.00
- AI Overages: $0.00
- Storage Overages: $0.00
- **Total**: $99.00

## Plan Comparison

### Upgrade Options

#### Enterprise Plan ($299/month)
- Unlimited users
- Unlimited AI calls
- 100 avatars
- 24/7 support
- Custom SLA
- SSO integration
- **Upgrade Now** button

### Downgrade Options

#### Starter Plan ($29/month)
- Up to 5 users
- 1,000 AI calls/month
- 5 avatars
- Email support
- **Downgrade** button

## Actions Available

- **Update Payment Method**: Change credit card
- **Download Invoice**: Get PDF receipts
- **Upgrade Plan**: Move to Enterprise
- **Cancel Subscription**: End service
- **Contact Sales**: Custom pricing

\newpage

# 10. Account Settings

**URL**: `/settings`  
**Access**: All authenticated users  
**Purpose**: Personal account preferences

![Account Settings](screenshots/10-account-settings.png)

## Profile Section

### Personal Information
- **Full Name**: Editable text field
- **Email Address**: Display only (contact support to change)
- **Profile Picture**: Upload avatar image
- **Phone Number**: Optional contact number

### Account Details
- **User ID**: Unique identifier
- **Account Created**: Registration date
- **Last Login**: Most recent login timestamp
- **Account Status**: Active/Inactive

## Security Section

### Password Management
- **Current Password**: Required for changes
- **New Password**: Min 8 characters, special chars required
- **Confirm Password**: Must match new password
- **Change Password** button

### Two-Factor Authentication
- **Status**: Enabled/Disabled
- **Method**: Authenticator app (Google Authenticator, Authy)
- **Backup Codes**: Download emergency codes
- **Enable 2FA** / **Disable 2FA** button

### Active Sessions
- **Current Session**: This device (Chrome on macOS)
- **Other Sessions**: List of active sessions
- **Revoke All** button to logout from all devices

## Notification Preferences

### Email Notifications
- ☑ Course updates and announcements
- ☑ Tutoring session reminders
- ☑ Weekly activity summary
- ☐ Marketing and promotional emails
- ☑ Security alerts

### In-App Notifications
- ☑ Real-time session notifications
- ☑ User mentions and replies
- ☑ System maintenance alerts
- ☐ Feature announcements

### Notification Frequency
- **Immediate**: Real-time notifications
- **Daily Digest**: Once per day summary
- **Weekly Digest**: Once per week summary

## Preferences Section

### Language & Region
- **Language**: English (US)
- **Timezone**: Pacific Time (PT)
- **Date Format**: MM/DD/YYYY
- **Time Format**: 12-hour

### Theme
- **Appearance**: Dark mode (current)
- **Auto**: Follow system preference
- **Light**: Light mode
- **Dark**: Dark mode

### Accessibility
- **Font Size**: Medium (Small, Medium, Large)
- **High Contrast**: Disabled
- **Screen Reader**: Optimized
- **Keyboard Navigation**: Enhanced

## Actions Available

- **Save Changes**: Update all settings
- **Reset to Defaults**: Restore default settings
- **Export Data**: Download personal data (GDPR)
- **Delete Account**: Permanently delete account

\newpage

# 11. Super Admin

**URL**: `/super-admin`  
**Access**: Superadmin only  
**Purpose**: Platform-wide administration

![Super Admin](screenshots/11-super-admin.png)

## AWS Credentials Management

### Credentials List

#### Production AWS Account
- **ID**: cred-001
- **Description**: Production AWS Account
- **Region**: us-east-1
- **Status**: Active ✓
- **Created**: January 1, 2024
- **Last Used**: February 12, 2026
- **Actions**: Edit, Test, Delete

### Add New Credentials

#### Form Fields
- **Access Key ID**: AWS access key (required)
- **Secret Access Key**: AWS secret key (required)
- **Region**: AWS region dropdown (required)
- **Description**: Credential description (optional)

#### Actions
- **Test Credentials**: Validate before saving
- **Save**: Store encrypted credentials
- **Cancel**: Discard changes

### Test Results
- **Status**: Success ✓
- **Message**: "Credentials are valid"
- **Services Tested**: S3, DynamoDB, Lambda
- **Response Time**: 234ms

## Platform Statistics

### Tenant Overview
- **Total Tenants**: 47 organizations
- **Active Tenants**: 43 organizations
- **Trial Tenants**: 12 organizations
- **Enterprise Tenants**: 8 organizations

### User Statistics
- **Total Users**: 1,247 users
- **Active Users (30 days)**: 892 users
- **New Users (this month)**: 156 users
- **Churned Users**: 23 users

### Usage Metrics
- **Total AI Calls**: 45,678 calls
- **Total Tokens**: 12.3M tokens
- **Total Cost**: $4,567.89
- **Average Cost/Tenant**: $97.19

### System Health
- **API Uptime**: 99.97%
- **Database Performance**: Excellent
- **Storage Used**: 234 GB / 1 TB
- **Backup Status**: Last backup 2 hours ago

## Tenant Management

### Tenant List
1. **MomTeach Academy** - Professional - 25 users - Active
2. **Lincoln Elementary** - Starter - 5 users - Active
3. **Washington High** - Enterprise - 150 users - Active

### Actions
- **View Details**: See tenant information
- **Impersonate**: Login as tenant admin
- **Suspend**: Temporarily disable tenant
- **Delete**: Permanently remove tenant

## System Configuration

### Feature Flags
- ☑ AI Course Generation (Global)
- ☑ Avatar Tutoring (Global)
- ☐ Beta Features (Selected tenants)
- ☑ Advanced Analytics (Enterprise only)

### Rate Limits
- **API Calls**: 1000/minute per tenant
- **AI Calls**: 100/hour per tenant
- **File Uploads**: 10 MB max size
- **Concurrent Sessions**: 50 per tenant

### Maintenance Mode
- **Status**: Disabled
- **Scheduled Maintenance**: None
- **Enable Maintenance Mode** button
- **Notification Message**: Custom message for users

## Audit Logs

### Recent Actions
1. **2026-02-12 12:15** - Superadmin logged in
2. **2026-02-12 11:30** - AWS credentials tested
3. **2026-02-12 10:45** - Tenant suspended (ID: tenant-123)
4. **2026-02-12 09:20** - Feature flag updated

### Export Options
- **Date Range**: Last 7 days, 30 days, 90 days, Custom
- **Action Type**: All, Login, Config, Tenant, User
- **Export Format**: CSV, JSON, PDF

\newpage
