# Video Upload System - Complete Guide

## ✅ SYSTEM STATUS: FULLY IMPLEMENTED

Your EduFlow platform **already supports direct video uploads**! The system has been designed to prioritize direct video uploads over YouTube embeds.

---

## 🎥 Video Upload Features

### 1. Direct Video Upload (Recommended) ✓

**Supported Formats:**
- MP4 (most compatible)
- WebM
- OGG

**Maximum File Size:** 500MB

**Storage Location:** `media/videos/`

**Player:** HTML5 `<video>` tag with:
- Native browser controls
- Download protection (`controlsList="nodownload"`)
- Right-click protection (`oncontextmenu="return false;"`)
- Auto-detection of video completion
- Progress tracking (shows "Mark Complete" at 90% watched)

---

### 2. YouTube/Vimeo Embed (Legacy) ✓

**Supported URLs:**
- `https://www.youtube.com/watch?v=VIDEO_ID`
- `https://youtu.be/VIDEO_ID`
- `https://www.youtube.com/embed/VIDEO_ID`
- `https://vimeo.com/VIDEO_ID`

**Auto-Conversion:**
- Watch URLs automatically converted to embed format
- Privacy-enhanced mode: `youtube-nocookie.com`
- Parameters: `rel=0&modestbranding=1&enablejsapi=1`

---

## 📝 How to Upload Videos (Instructor Guide)

### Step 1: Navigate to Course Management

1. Go to **Instructor Dashboard**
2. Click **"My Courses"**
3. Select the course you want to add a lesson to
4. Click **"Edit Course"** or **"Manage Curriculum"**

### Step 2: Add New Lesson

1. Click **"Add Lesson"** button
2. Fill in lesson details:
   - **Lesson Title** (required)
   - **Lesson Description** (optional)
   - **Content Type**: Select **"Video"**
   - **Lesson Order**: Auto-filled (can be changed)
   - **Duration**: Estimated minutes

### Step 3: Choose Video Source

You'll see two options:

#### Option A: Upload Video File (Recommended) ✓

```
○ Upload Video File (Recommended)
  [Choose File] No file chosen
  Supported formats: MP4, WebM, OGG | Max 500MB
```

**Steps:**
1. Select the radio button **"Upload Video File"**
2. Click **"Choose File"**
3. Select your video file (MP4 recommended)
4. Wait for upload to complete
5. Click **"Add Lesson"**

**Benefits:**
- ✅ No YouTube account needed
- ✅ No embedding restrictions
- ✅ Full control over content
- ✅ Works offline (once loaded)
- ✅ No ads or YouTube branding
- ✅ Better privacy for students

#### Option B: YouTube/Vimeo URL (Legacy)

```
○ YouTube/Vimeo URL (Legacy)
  [https://www.youtube.com/embed/...]
  YouTube or Vimeo embed URL
```

**Steps:**
1. Select the radio button **"YouTube/Vimeo URL"**
2. Paste your YouTube URL (any format)
3. Click **"Add Lesson"**

**Supported URL Formats:**
- `https://www.youtube.com/watch?v=TIB_eWDSMt4`
- `https://youtu.be/TIB_eWDSMt4`
- `https://www.youtube-nocookie.com/embed/TIB_eWDSMt4`

---

## 🔧 Technical Implementation

### Database Model (Lesson)

```python
class Lesson(models.Model):
    # ... other fields ...
    
    video_url = models.URLField(
        blank=True,
        null=True,
        help_text='YouTube or Vimeo URL (automatically converted to embed format)'
    )
    
    video_file = models.FileField(
        upload_to='videos/',
        blank=True,
        null=True,
        help_text='Direct video file upload (MP4, WebM, OGG)'
    )
    
    # ... other fields ...
```

### Template Logic (lesson_view.html)

```django
{% if lesson.content_type == 'video' %}
    {% if lesson.video_file %}
        <!-- Direct Video Upload (HTML5 Player) -->
        <video id="lessonVideo" class="w-100 shadow rounded" controls 
               controlsList="nodownload" oncontextmenu="return false;">
            <source src="{{ lesson.video_file.url }}" type="video/mp4">
            <source src="{{ lesson.video_file.url }}" type="video/webm">
            <source src="{{ lesson.video_file.url }}" type="video/ogg">
            Your browser does not support the video tag.
        </video>
    {% elif lesson.video_url %}
        <!-- YouTube/Vimeo Embed (Legacy) -->
        <iframe id="lessonVideo" src="{{ embed_url }}" 
                frameborder="0" allowfullscreen></iframe>
    {% endif %}
{% endif %}
```

**Priority:** `video_file` is checked first, then `video_url` as fallback.

### View Logic (courses/views.py)

```python
# Handle file uploads
if content_type == 'video' and 'video_file' in request.FILES:
    lesson.video_file = request.FILES['video_file']
    lesson.video_url = None  # Clear URL if file is uploaded
    lesson.save()
elif content_type == 'video' and video_url:
    lesson.video_url = video_url
    lesson.save()
```

### URL Conversion (courses/utils.py)

```python
def get_embed_url(url):
    """Convert YouTube watch URL to embed URL"""
    video_info = extract_video_id(url)
    
    if video_info:
        platform, video_id = video_info
        
        if platform == 'youtube':
            return f'https://www.youtube-nocookie.com/embed/{video_id}?rel=0&modestbranding=1&enablejsapi=1'
        elif platform == 'vimeo':
            return f'https://player.vimeo.com/video/{video_id}'
    
    return url
```

---

## 🎬 Video Player Features

### HTML5 Video Player (Direct Uploads)

**Features:**
- ✅ Play/Pause controls
- ✅ Volume control
- ✅ Fullscreen mode
- ✅ Playback speed control
- ✅ Progress bar with seeking
- ✅ Download protection
- ✅ Right-click protection
- ✅ Auto-completion detection

**JavaScript Events:**
```javascript
videoElement.addEventListener('ended', function() {
    // Show "Mark Complete" button when video ends
    actions.style.display = 'block';
});

videoElement.addEventListener('timeupdate', function() {
    const progress = (videoElement.currentTime / videoElement.duration) * 100;
    if (progress >= 90) {
        // Show button at 90% completion
        actions.style.display = 'block';
    }
});
```

### YouTube Embed Player (Legacy)

**Features:**
- ✅ Privacy-enhanced mode (`youtube-nocookie.com`)
- ✅ No related videos (`rel=0`)
- ✅ Minimal branding (`modestbranding=1`)
- ✅ JavaScript API enabled (`enablejsapi=1`)
- ✅ Fullscreen support

**Limitations:**
- ❌ Requires internet connection
- ❌ Subject to YouTube embedding restrictions
- ❌ May show YouTube branding
- ❌ Depends on YouTube availability

---

## 🚀 Migration from YouTube to Direct Uploads

### Why Migrate?

1. **No Embedding Restrictions** - Your videos always work
2. **Better Privacy** - No YouTube tracking
3. **Professional Appearance** - No YouTube branding
4. **Offline Support** - Videos cached by browser
5. **Full Control** - You own the content delivery

### Migration Steps

#### For Existing Lessons:

1. **Download Your YouTube Videos:**
   - Use YouTube Studio to download your own videos
   - Or use tools like `youtube-dl` (for your own content only)

2. **Edit Existing Lessons:**
   - Go to **"Edit Course"** → **"Lessons"**
   - Click **"Edit"** on the lesson with YouTube video
   - Change **Content Type** to **"Video"**
   - Select **"Upload Video File"**
   - Upload your downloaded video
   - Click **"Save Changes"**

3. **Verify:**
   - View the lesson as a student
   - Confirm video plays correctly
   - Test completion tracking

#### For New Lessons:

- Always choose **"Upload Video File"** option
- Keep videos under 500MB (compress if needed)
- Use MP4 format for best compatibility

---

## 📊 File Size Optimization

### Recommended Video Settings

**Resolution:**
- 1080p (1920x1080) - High quality
- 720p (1280x720) - Good quality, smaller file
- 480p (854x480) - Acceptable quality, smallest file

**Bitrate:**
- 1080p: 5-8 Mbps
- 720p: 2.5-5 Mbps
- 480p: 1-2.5 Mbps

**Codec:**
- H.264 (MP4) - Best compatibility
- VP9 (WebM) - Better compression
- Theora (OGG) - Open source

### Compression Tools

**Free Tools:**
- **HandBrake** (Windows, Mac, Linux)
- **FFmpeg** (Command line)
- **VLC Media Player** (Convert/Save feature)

**Online Tools:**
- **CloudConvert** (cloudconvert.com)
- **FreeConvert** (freeconvert.com)

**Example FFmpeg Command:**
```bash
ffmpeg -i input.mp4 -c:v libx264 -crf 23 -preset medium -c:a aac -b:a 128k output.mp4
```

---

## 🔒 Security Features

### Video Protection

1. **Download Prevention:**
   ```html
   <video controlsList="nodownload" oncontextmenu="return false;">
   ```

2. **Right-Click Protection:**
   - Prevents "Save Video As" option
   - Disables context menu

3. **URL Obfuscation:**
   - Videos served through Django media URLs
   - Can be protected with authentication

### Access Control

**Current Implementation:**
- Only enrolled students can view lessons
- Login required to access course content
- Enrollment verification on each lesson view

**Future Enhancements:**
- Token-based video URLs
- Time-limited access links
- Watermarking support

---

## 🐛 Troubleshooting

### Issue 1: Video Not Playing

**Symptoms:**
- Black screen
- "Video format not supported" error

**Solutions:**
1. **Check File Format:**
   - Ensure video is MP4, WebM, or OGG
   - Re-encode if necessary

2. **Check File Size:**
   - Must be under 500MB
   - Compress if too large

3. **Check Browser:**
   - Update to latest version
   - Try different browser (Chrome, Firefox, Safari)

4. **Check Media Settings:**
   - Verify `MEDIA_URL` and `MEDIA_ROOT` in `settings.py`
   - Ensure media files are served correctly

### Issue 2: Upload Fails

**Symptoms:**
- "File too large" error
- Upload progress stuck

**Solutions:**
1. **Increase Upload Limits:**
   ```python
   # settings.py
   DATA_UPLOAD_MAX_MEMORY_SIZE = 524288000  # 500MB
   FILE_UPLOAD_MAX_MEMORY_SIZE = 524288000  # 500MB
   ```

2. **Check Server Configuration:**
   - Nginx: `client_max_body_size 500M;`
   - Apache: `LimitRequestBody 524288000`

3. **Use Chunked Upload:**
   - Consider implementing chunked upload for large files
   - Use libraries like `django-chunked-upload`

### Issue 3: Slow Loading

**Symptoms:**
- Video takes long to start
- Buffering issues

**Solutions:**
1. **Compress Video:**
   - Reduce bitrate
   - Lower resolution
   - Use better codec

2. **Enable Streaming:**
   - Ensure server supports HTTP range requests
   - Configure proper MIME types

3. **Use CDN:**
   - Serve videos from CDN for faster delivery
   - Consider AWS S3 + CloudFront

---

## 📈 Best Practices

### For Instructors

1. **Video Quality:**
   - Use 720p for most lessons (good balance)
   - Use 1080p only for detailed demonstrations
   - Keep videos under 15 minutes when possible

2. **File Naming:**
   - Use descriptive names: `lesson-01-introduction.mp4`
   - Avoid special characters
   - Use lowercase and hyphens

3. **Content Organization:**
   - Break long content into multiple lessons
   - Add clear descriptions
   - Set accurate duration

4. **Testing:**
   - Always preview after upload
   - Test on different devices
   - Verify completion tracking works

### For Platform Admins

1. **Storage Management:**
   - Monitor disk space usage
   - Set up automatic backups
   - Consider cloud storage (S3, Azure Blob)

2. **Performance:**
   - Enable video compression on upload
   - Implement CDN for video delivery
   - Use video streaming protocols (HLS, DASH)

3. **Security:**
   - Implement token-based URLs
   - Add watermarking
   - Monitor for unauthorized access

---

## 🎯 Summary

### Current System Capabilities

✅ **Direct Video Upload** - Fully implemented
✅ **HTML5 Video Player** - With completion tracking
✅ **YouTube/Vimeo Embed** - Legacy support
✅ **Auto URL Conversion** - Watch to embed
✅ **File Upload Form** - User-friendly interface
✅ **Multiple Format Support** - MP4, WebM, OGG
✅ **Download Protection** - Basic security
✅ **Progress Tracking** - Auto-completion detection

### Recommended Workflow

1. **Create Course** → **Add Lessons** → **Upload Videos**
2. Use **Direct Upload** for new content
3. Keep videos under **500MB**
4. Use **MP4 format** for compatibility
5. Test on **multiple devices**

---

## 📚 Related Files

- **Model:** `courses/models.py` (Lesson model)
- **Views:** `courses/views.py` (add_lesson, edit_lesson)
- **Template:** `templates/courses/add_lesson.html` (upload form)
- **Template:** `templates/courses/lesson_view.html` (video player)
- **Utils:** `courses/utils.py` (URL conversion)
- **Settings:** `EduFlow/settings.py` (media configuration)

---

**Your video upload system is ready to use!** 🎉

Instructors can now upload videos directly without relying on YouTube embeds.
