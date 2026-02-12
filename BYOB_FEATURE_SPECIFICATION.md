# BYOB (Bring Your Own Book) Feature Specification

## Overview
The BYOB feature allows teachers to upload existing course materials (textbooks, workbooks, PDFs, presentations) and have AI automatically transform them into interactive, gamified course content with tutorials, exercises, activities, and quizzes.

---

## 1. Feature Goals

### Primary Goals
1. Enable teachers to digitize existing course materials quickly
2. Reduce content creation time from hours to minutes
3. Maintain consistency with existing curriculum
4. Generate supplementary interactive materials automatically
5. Provide flexibility between AI-generated and uploaded content

### Success Metrics
- Upload-to-publish time: < 10 minutes per course
- Content extraction accuracy: > 95%
- Teacher satisfaction: > 4.5/5 stars
- Adoption rate: > 60% of teachers use BYOB within 3 months

---

## 2. User Workflows

### 2.1 Teacher Upload Workflow

```
1. Navigate to Course Management (Super Admin → Manage Courses)
2. Click "Create Course" button
3. Select creation method:
   - "AI Generate" (existing)
   - "Upload Materials (BYOB)" (new)
4. Upload file(s):
   - Drag-and-drop or file browser
   - Multiple files supported
   - Progress indicator shows upload %
5. Preview uploaded content:
   - Extracted text preview
   - Page/slide thumbnails
   - Detected structure (chapters, sections)
6. Configure AI processing:
   - Select grade level
   - Select subject
   - Select curriculum alignment (Common Core, IB, etc.)
   - Choose content types to generate:
     ☑ Tutorial scripts
     ☑ Practice exercises
     ☑ Gamified activities
     ☑ Quiz questions
7. Review cost estimate:
   - "Processing will cost ~50 credits"
   - "Estimated time: 3-5 minutes"
8. Click "Process with AI"
9. Monitor processing status:
   - Extracting content... (30%)
   - Structuring chapters... (50%)
   - Generating materials... (80%)
   - Finalizing... (100%)
10. Review AI-generated materials:
    - Chapter structure
    - Tutorial scripts
    - Exercises
    - Activities
    - Quizzes
11. Edit and refine as needed
12. Publish course
```

### 2.2 Super Admin Library Management Workflow

```
1. Navigate to Super Admin → Library Management
2. View library hierarchy:
   - Curriculum (Common Core, IB, State Standards)
     - Grade Level (5th Grade, 6th Grade)
       - Subject (Mathematics, Science)
         - Chapter (Individual chapters)
3. Toggle library source at any level:
   - 🤖 AI-generated only
   - 📚 BYOB only
   - 🔀 Hybrid (both available)
4. Set default for new courses
5. Override at lower levels if needed
6. View usage analytics:
   - % courses using AI vs BYOB
   - Most popular subjects
   - Upload frequency
7. Bulk operations:
   - Enable BYOB for entire curriculum
   - Disable AI for specific grade levels
   - Reset to defaults
```

---

## 3. Technical Architecture

### 3.1 Upload Pipeline

```
┌─────────────┐
│   Frontend  │
│  (React)    │
└──────┬──────┘
       │ Upload file
       ▼
┌─────────────┐
│   S3 Bucket │ ← Store original file
│  (Raw)      │   tenants/{tenant_id}/uploads/{upload_id}/original.pdf
└──────┬──────┘
       │ Trigger Lambda
       ▼
┌─────────────┐
│  Lambda     │
│  (Extract)  │ ← Extract text, images, structure
└──────┬──────┘
       │ Store extracted data
       ▼
┌─────────────┐
│  Databricks │ ← Store metadata
│  (Metadata) │   upload_id, file_type, page_count, etc.
└──────┬──────┘
       │ Trigger MCP workflow
       ▼
┌─────────────┐
│ MCP Gateway │
│ (AI Process)│ ← Generate supplementary materials
└──────┬──────┘
       │ Store results
       ▼
┌─────────────┐
│  Databricks │ ← Store course structure
│  (Courses)  │   chapters, exercises, quizzes, etc.
└─────────────┘
```

### 3.2 File Processing

#### Supported Formats
| Format | Max Size | Processing Method | Estimated Time |
|--------|----------|-------------------|----------------|
| PDF    | 50 MB    | AWS Textract OCR  | 1-3 min        |
| DOCX   | 25 MB    | python-docx       | 30-60 sec      |
| PPT    | 50 MB    | python-pptx       | 1-2 min        |
| TXT    | 10 MB    | Direct read       | 10-20 sec      |

#### Content Extraction
```python
class ContentExtractor:
    async def extract_pdf(self, file_path: str) -> ExtractedContent:
        """Extract text and images from PDF using AWS Textract"""
        # 1. Upload to S3
        # 2. Call Textract StartDocumentTextDetection
        # 3. Poll for completion
        # 4. Parse results into structured format
        # 5. Extract images separately
        # 6. Return ExtractedContent object
        
    async def extract_docx(self, file_path: str) -> ExtractedContent:
        """Extract text and images from DOCX"""
        # 1. Parse with python-docx
        # 2. Extract paragraphs, headings, tables
        # 3. Extract embedded images
        # 4. Preserve formatting metadata
        # 5. Return ExtractedContent object
        
    async def extract_pptx(self, file_path: str) -> ExtractedContent:
        """Extract text and images from PowerPoint"""
        # 1. Parse with python-pptx
        # 2. Extract slide titles and content
        # 3. Extract speaker notes
        # 4. Extract images and charts
        # 5. Return ExtractedContent object
```

### 3.3 AI Content Structuring (MCP Workflow)

```python
class BYOBContentProcessor:
    async def process_upload(
        self, 
        context: TenantContext, 
        upload_id: str,
        config: ProcessingConfig
    ) -> ProcessedCourse:
        """
        MCP workflow to transform uploaded content into course
        """
        # 1. Tenant Guard validation
        await self.tenant_guard.validate(context, "byob_process", {
            "upload_id": upload_id
        })
        
        # 2. Reserve credits (50 credits)
        reservation_id = await self.reserve_quota(
            context.tenant_id, 
            "credits", 
            50
        )
        
        try:
            # 3. Load extracted content
            extracted = await self.load_extracted_content(upload_id)
            
            # 4. AI: Structure into chapters
            chapters = await self.gemini_client.generate(
                prompt=f"""
                Analyze this educational content and structure it into chapters.
                Content: {extracted.text}
                Grade Level: {config.grade_level}
                Subject: {config.subject}
                
                Return JSON with chapters, each containing:
                - title
                - description
                - key_concepts
                - learning_objectives
                - estimated_duration_minutes
                """,
                model="gemini-2.0-flash",
                response_format="json"
            )
            
            # 5. AI: Generate tutorial scripts
            tutorials = []
            for chapter in chapters:
                script = await self.gemini_client.generate(
                    prompt=f"""
                    Create an engaging tutorial script for an AI tutor.
                    Chapter: {chapter.title}
                    Key Concepts: {chapter.key_concepts}
                    Duration: 15-20 minutes
                    
                    Include:
                    - Introduction hook
                    - Concept explanations with examples
                    - Interactive questions for students
                    - Summary and key takeaways
                    """,
                    model="gemini-2.0-flash"
                )
                tutorials.append(script)
            
            # 6. AI: Generate exercises
            exercises = []
            for chapter in chapters:
                problems = await self.gemini_client.generate(
                    prompt=f"""
                    Create 5-10 practice problems for this chapter.
                    Chapter: {chapter.title}
                    Key Concepts: {chapter.key_concepts}
                    Grade Level: {config.grade_level}
                    
                    For each problem include:
                    - Problem statement
                    - Difficulty level (easy/medium/hard)
                    - Hints (3 progressive hints)
                    - Step-by-step solution
                    - Common mistakes to avoid
                    """,
                    model="gemini-2.0-flash",
                    response_format="json"
                )
                exercises.append(problems)
            
            # 7. AI: Generate gamified activities
            activities = []
            for chapter in chapters:
                activity = await self.gemini_client.generate(
                    prompt=f"""
                    Design a gamified learning activity for this chapter.
                    Chapter: {chapter.title}
                    Key Concepts: {chapter.key_concepts}
                    
                    Activity types to choose from:
                    - Matching game
                    - Fill-in-the-blank challenge
                    - Drag-and-drop sorting
                    - Multiple choice race
                    - Word puzzle
                    
                    Include:
                    - Activity type
                    - Instructions
                    - Game elements (items, answers, distractors)
                    - Points awarded
                    - Time limit
                    """,
                    model="gemini-2.0-flash",
                    response_format="json"
                )
                activities.append(activity)
            
            # 8. AI: Generate quiz questions
            quizzes = []
            for chapter in chapters:
                questions = await self.gemini_client.generate(
                    prompt=f"""
                    Create 10-15 quiz questions for this chapter.
                    Chapter: {chapter.title}
                    Key Concepts: {chapter.key_concepts}
                    
                    Question types:
                    - Multiple choice (60%)
                    - True/False (20%)
                    - Short answer (20%)
                    
                    For each question include:
                    - Question text
                    - Answer options (for MC)
                    - Correct answer
                    - Explanation
                    - Difficulty level
                    - Points value
                    """,
                    model="gemini-2.0-flash",
                    response_format="json"
                )
                quizzes.append(questions)
            
            # 9. Store in Databricks
            course_id = await self.store_course(
                context=context,
                chapters=chapters,
                tutorials=tutorials,
                exercises=exercises,
                activities=activities,
                quizzes=quizzes,
                source="byob",
                original_upload_id=upload_id
            )
            
            # 10. Commit reservation
            await self.commit_reservation(reservation_id)
            
            # 11. Audit log
            await self.audit_log(context, "byob_processed", {
                "upload_id": upload_id,
                "course_id": course_id,
                "chapters_count": len(chapters)
            })
            
            return ProcessedCourse(
                course_id=course_id,
                chapters=chapters,
                status="ready_for_review"
            )
            
        except Exception as e:
            # Release reservation on failure
            await self.release_reservation(reservation_id)
            raise
```

### 3.4 Library Management Data Model

```python
class LibraryConfig:
    """Configuration for course library sources"""
    
    id: UUID
    tenant_id: UUID
    level: str  # curriculum, grade, subject, chapter
    level_value: str  # e.g., "Common Core", "5th Grade", "Mathematics"
    source_type: str  # ai_only, byob_only, hybrid
    is_default: bool
    created_by: UUID
    created_at: datetime
    updated_at: datetime

class CourseLibrary:
    """Hierarchical library structure"""
    
    curriculum: str  # "Common Core", "IB", "State Standards"
    grade_levels: List[GradeLevel]
    
class GradeLevel:
    name: str  # "5th Grade"
    subjects: List[Subject]
    library_config: LibraryConfig
    
class Subject:
    name: str  # "Mathematics"
    chapters: List[Chapter]
    library_config: LibraryConfig
    
class Chapter:
    id: UUID
    title: str
    source: str  # "ai", "byob", "hybrid"
    library_config: Optional[LibraryConfig]
```

---

## 4. Database Schema Updates

```sql
-- Uploaded files tracking
CREATE TABLE uploaded_files (
    id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    user_id UUID NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    file_type VARCHAR(10) NOT NULL, -- pdf, docx, pptx, txt
    file_size_bytes BIGINT NOT NULL,
    s3_key VARCHAR(500) NOT NULL,
    upload_status VARCHAR(20) NOT NULL, -- uploading, uploaded, processing, processed, failed
    processing_started_at TIMESTAMP,
    processing_completed_at TIMESTAMP,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Extracted content from uploads
CREATE TABLE extracted_content (
    id UUID PRIMARY KEY,
    upload_id UUID REFERENCES uploaded_files(id),
    tenant_id UUID NOT NULL,
    extracted_text TEXT,
    page_count INT,
    image_count INT,
    structure_data JSONB, -- chapters, sections, headings
    metadata JSONB, -- author, title, subject, etc.
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Library configuration
CREATE TABLE library_configs (
    id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    level VARCHAR(20) NOT NULL, -- curriculum, grade, subject, chapter
    level_value VARCHAR(100) NOT NULL,
    source_type VARCHAR(20) NOT NULL, -- ai_only, byob_only, hybrid
    is_default BOOLEAN DEFAULT FALSE,
    created_by UUID NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(tenant_id, level, level_value)
);

-- Course source tracking
ALTER TABLE courses ADD COLUMN source VARCHAR(20) DEFAULT 'ai'; -- ai, byob, hybrid
ALTER TABLE courses ADD COLUMN original_upload_id UUID REFERENCES uploaded_files(id);
ALTER TABLE courses ADD COLUMN processing_config JSONB; -- grade_level, subject, curriculum, etc.

-- Chapter content with source tracking
ALTER TABLE chapter_content ADD COLUMN source VARCHAR(20) DEFAULT 'ai'; -- ai, byob, manual
ALTER TABLE chapter_content ADD COLUMN generation_metadata JSONB; -- model, prompt, cost, etc.
```

---

## 5. API Endpoints

### 5.1 Upload Endpoints

```python
# Upload file
POST /api/v1/courses/upload
Content-Type: multipart/form-data
Authorization: Bearer {token}

Request:
- file: File (PDF, DOCX, PPT, TXT)
- grade_level: string
- subject: string
- curriculum: string (optional)

Response:
{
    "upload_id": "uuid",
    "file_name": "textbook.pdf",
    "file_size": 15728640,
    "status": "uploaded",
    "estimated_processing_time_seconds": 180
}

# Get upload status
GET /api/v1/courses/upload/{upload_id}/status
Authorization: Bearer {token}

Response:
{
    "upload_id": "uuid",
    "status": "processing",
    "progress_percentage": 65,
    "current_step": "Generating exercises",
    "estimated_completion_seconds": 45
}

# Process uploaded content
POST /api/v1/courses/upload/{upload_id}/process
Authorization: Bearer {token}

Request:
{
    "generate_tutorials": true,
    "generate_exercises": true,
    "generate_activities": true,
    "generate_quizzes": true,
    "curriculum_alignment": "Common Core"
}

Response:
{
    "course_id": "uuid",
    "status": "processing",
    "estimated_cost_credits": 50,
    "estimated_time_minutes": 5
}
```

### 5.2 Library Management Endpoints

```python
# Get library configuration
GET /api/v1/library/config
Authorization: Bearer {token}

Response:
{
    "curriculum": [
        {
            "name": "Common Core",
            "source_type": "hybrid",
            "is_default": true,
            "grade_levels": [
                {
                    "name": "5th Grade",
                    "source_type": "byob_only",
                    "subjects": [
                        {
                            "name": "Mathematics",
                            "source_type": "ai_only"
                        }
                    ]
                }
            ]
        }
    ]
}

# Update library configuration
PUT /api/v1/library/config
Authorization: Bearer {token}

Request:
{
    "level": "subject",
    "level_value": "Mathematics",
    "parent_level": "grade",
    "parent_value": "5th Grade",
    "source_type": "hybrid"
}

Response:
{
    "config_id": "uuid",
    "updated": true
}

# Get library usage analytics
GET /api/v1/library/analytics
Authorization: Bearer {token}

Response:
{
    "total_courses": 150,
    "ai_generated": 90,
    "byob_uploaded": 45,
    "hybrid": 15,
    "most_popular_subjects": [
        {"subject": "Mathematics", "count": 45},
        {"subject": "Science", "count": 38}
    ],
    "upload_frequency": {
        "daily": 3.2,
        "weekly": 22.4,
        "monthly": 89.6
    }
}
```

---

## 6. UI Components

### 6.1 Upload Modal

```typescript
interface UploadModalProps {
  isOpen: boolean;
  onClose: () => void;
  onUploadComplete: (uploadId: string) => void;
}

const UploadModal: React.FC<UploadModalProps> = ({
  isOpen,
  onClose,
  onUploadComplete
}) => {
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  
  const handleUpload = async () => {
    // Upload file with progress tracking
    // Show preview
    // Trigger AI processing
  };
  
  return (
    <Modal isOpen={isOpen} onClose={onClose}>
      <div className="space-y-6">
        <h2>Upload Course Materials</h2>
        
        {/* Drag-and-drop zone */}
        <DropZone
          accept=".pdf,.docx,.pptx,.txt"
          maxSize={50 * 1024 * 1024}
          onDrop={setFile}
        />
        
        {/* File info */}
        {file && (
          <FileInfo
            name={file.name}
            size={file.size}
            type={file.type}
          />
        )}
        
        {/* Configuration */}
        <div className="grid grid-cols-2 gap-4">
          <Select label="Grade Level" options={gradeLevels} />
          <Select label="Subject" options={subjects} />
          <Select label="Curriculum" options={curriculums} />
        </div>
        
        {/* Content generation options */}
        <div className="space-y-2">
          <Checkbox label="Generate tutorial scripts" defaultChecked />
          <Checkbox label="Generate practice exercises" defaultChecked />
          <Checkbox label="Generate gamified activities" defaultChecked />
          <Checkbox label="Generate quiz questions" defaultChecked />
        </div>
        
        {/* Cost estimate */}
        <CostEstimate credits={50} timeMinutes={5} />
        
        {/* Upload button */}
        <Button
          onClick={handleUpload}
          disabled={!file || uploading}
          loading={uploading}
        >
          {uploading ? `Uploading... ${progress}%` : 'Upload & Process'}
        </Button>
      </div>
    </Modal>
  );
};
```

### 6.2 Library Management Panel

```typescript
interface LibraryManagementProps {
  tenantId: string;
}

const LibraryManagement: React.FC<LibraryManagementProps> = ({
  tenantId
}) => {
  const [config, setConfig] = useState<LibraryConfig | null>(null);
  
  return (
    <div className="space-y-6">
      <h2>Course Library Management</h2>
      
      {/* Hierarchy tree */}
      <div className="border rounded-lg p-4">
        {config?.curriculum.map(curr => (
          <CurriculumNode
            key={curr.name}
            curriculum={curr}
            onToggle={(level, value, sourceType) => {
              updateLibraryConfig(level, value, sourceType);
            }}
          />
        ))}
      </div>
      
      {/* Usage analytics */}
      <div className="grid grid-cols-3 gap-4">
        <StatCard
          label="AI-Generated Courses"
          value={90}
          icon={<RobotIcon />}
        />
        <StatCard
          label="BYOB Uploaded Courses"
          value={45}
          icon={<BookIcon />}
        />
        <StatCard
          label="Hybrid Courses"
          value={15}
          icon={<MixIcon />}
        />
      </div>
      
      {/* Bulk operations */}
      <div className="flex gap-4">
        <Button onClick={() => enableBYOBForAll()}>
          Enable BYOB for All
        </Button>
        <Button onClick={() => resetToDefaults()}>
          Reset to Defaults
        </Button>
      </div>
    </div>
  );
};
```

---

## 7. Testing Strategy

### 7.1 Unit Tests
- File upload validation
- Content extraction accuracy
- AI prompt generation
- Library configuration logic

### 7.2 Integration Tests
- End-to-end upload workflow
- MCP workflow execution
- Database transactions
- S3 file operations

### 7.3 Property-Based Tests
- Content extraction preserves information
- AI-generated materials match curriculum
- Library configurations cascade correctly
- Tenant isolation maintained

---

## 8. Rollout Plan

### Phase 1: MVP (Week 1-2)
- ✅ File upload (PDF only)
- ✅ Basic content extraction
- ✅ Simple chapter structuring
- ✅ Tutorial script generation

### Phase 2: Enhanced Processing (Week 3-4)
- ✅ Support DOCX, PPT, TXT
- ✅ OCR for scanned PDFs
- ✅ Exercise generation
- ✅ Quiz generation

### Phase 3: Gamification (Week 5-6)
- ✅ Activity generation
- ✅ Points and badges
- ✅ Leaderboards

### Phase 4: Library Management (Week 7-8)
- ✅ Multi-level configuration
- ✅ Usage analytics
- ✅ Bulk operations

---

## 9. Success Criteria

### Technical
- ✅ Upload success rate > 99%
- ✅ Content extraction accuracy > 95%
- ✅ Processing time < 5 minutes per course
- ✅ Zero cross-tenant data leaks

### Business
- ✅ 60% teacher adoption within 3 months
- ✅ Average rating > 4.5/5 stars
- ✅ 40% reduction in content creation time
- ✅ 30% increase in course creation volume

---

**Status**: Requirements defined, ready for design phase
**Next Steps**: Create design document with detailed architecture and implementation plan
