# FitVision Software Requirements Specification (SRS)

## 1. Authors

- Stanislav Kovalev
- Mariia Safonova
- Diana Yarmukhametova
- Kirill Matievich

## 2. Introduction

FitVision is a mobile application for reviewing squat technique on video. Users record a set on their phone or select an existing video. After processing, the app shows how many squats they completed and when each repetition occurred. If the system detects a technique error, the app should identify the repetition and explain what the user can change in the next set.

The current development stage focuses on counting squats in side-view videos. The analysis module can already identify individual repetitions in these recordings. The mobile app currently displays mock results. Front-view analysis and technique assessment are planned for later stages.

## 3. Glossary

1. **Set** - a series of squats performed by one person and captured in a single recording.
2. **Completed repetition** - one squat from the start of the descent until the person returns to the standing position.
3. **Bottom position** - the point in a repetition at which the knee reaches maximum flexion. In a side-view video, the analysis module identifies this point by finding the smallest measured angle between the thigh and lower leg of the tracked leg.
4. **Technique error** - a deviation from the expected movement that the system can detect for a given exercise and camera view.
5. **Analysis task** - a request to process one recording. The app uses the task ID to retrieve the processing status and the final result.

## 4. Actors

**I. User.** A person who wants to review a set of squats. The user selects the camera view, chooses or records a video, starts the analysis and reviews the results. The phone’s camera and file picker provide the recording. FitVision handles all subsequent processing.

## 5. Functional Requirements

**Target workflow for reviewing a set**

```mermaid
flowchart TD
    A["User selects a camera view and video"] --> B{"Are the view and file supported?"}
    B -->|No| C["App explains why"]
    C --> A
    B -->|Yes| D["User starts the analysis"]
    D --> E{"Was the video processed successfully?"}
    E -->|No| F["App reports the cause of the failure"]
    E -->|Yes| G["App shows the repetition count and time intervals"]
    G --> H{"Could the system assess this repetition?"}
    H -->|Yes| I["App shows the assessment and any detected errors"]
    H -->|No| J["App marks the assessment as unavailable"]
```

### 5.1. Use Case - Prepare a Video of a Set

**Actor:** User.  
**Goal:** Select or record a video of the set and specify the camera view for analysis.

**Main Scenario**

1. The user selects the camera view and taps **Select video**.
2. The app opens the phone’s file picker. The user selects a recording.
3. The app checks the file format and size.
4. The app displays the file name. The user can replace the video or proceed to upload it.

**Alternative Scenarios**

- **1a. The user wants to record a set.** The user taps **Record video**, records the set and stops recording. The app selects the new video. The scenario resumes at step 3.
- **1b. The selected view is not yet available.** The app lists the supported views. The user can change the selection before uploading.
- **3a. The file fails validation.** The app explains why and prompts the user to return to step 2. The prototype accepts MP4, MOV and AVI files up to and including 100 MiB.

### 5.2. Use Case - Submit a Set for Analysis

**Actor:** User.  
**Goal:** Submit the selected video and receive the analysis result.  
**Preconditions:** The user has prepared a recording and selected a supported camera view.

**Main Scenario**

1. The user starts the analysis.
2. The server creates an analysis task and returns a temporary upload URL. The app uploads the video to that URL and confirms that the upload is complete.
3. The server sends the recording for processing. The app indicates that analysis is in progress.
4. When processing finishes, the app displays the result for the submitted recording.

**Alternative Scenarios**

- **2a. The upload is interrupted.** The app tells the user that the upload failed.
- **3a. The video file is corrupt.** The app reports that it could not read the file and prompts the user to select another recording.

### 5.3. Use Case - Review Repetitions

**Actor:** User.  
**Goal:** Find out how many squats were completed and when each one occurred in the video.  
**Preconditions:** The system has finished processing a side-view recording of the set.

**Main Scenario**

1. The user sees the number of completed squats on the results screen.
2. The app lists the repetitions in chronological order. Each entry shows the repetition number and its start and end times in seconds from the beginning of the video.
3. The user uses the repetition number and time interval to locate a particular squat in the recording.

**Alternative Scenarios**

- **1a. The final squat ends during the descent.** The system counts only completed repetitions. If the video shows three complete squats and the start of a fourth, the app displays three intervals at step 2.
- **1b. There are no completed repetitions.** If the person remains visible and standing throughout the recording, the app displays a count of zero and an empty list. The scenario ends.

### 5.4. Use Case - Review Technique for a Repetition

*Planned feature.*

**Actor:** User.  
**Goal:** Identify where a technique error occurred in the set and understand what to change on the next attempt.  
**Preconditions:** Technique assessment is available for the selected camera view. The system has finished processing the recording.

**Main Scenario**

1. The user opens the results for the set and locates a repetition by its number and time interval.
2. The app displays the technique errors detected during that repetition.
3. The user reads the description of each error and the corresponding recommendation.

**Alternative Scenarios**

- **1a. No person is visible at any point in the video.** The app explains why it cannot display a list of repetitions and prompts the user to record the set again.
- **2a. The assessment is complete and no predefined errors were detected.** The app displays this finding next to the repetition. The scenario ends.
- **2b. Part of the movement is obscured.** The app indicates which repetitions the system could assess and which lacked sufficient data.

## 6. System-Wide Functional Requirements

1. **Matching recordings to results.** The system must retain the same task ID from upload through result retrieval. If the second of two submitted videos finishes processing first, the app must still display each result with the correct recording.
2. **Repetition boundaries.** For each completed squat, the system must store three timestamps in chronological order - start, bottom position and end. All three must fall within the recording. The reported repetition count must equal the number of entries in the list.
3. **Time units.** The analysis module must return timestamps in milliseconds. The app must display them in seconds. For example, 2,600 ms appears as 2.6 s on the screen.
4. **Technique assessment.** For each repetition, the system must record whether it could assess the movement and list any detected errors. The app may report that no errors were detected only after a successful assessment.

## 7. Non-Functional Requirements

### a. Operating Environment

The user runs the mobile app on a phone. Recording a video requires camera access. Uploading a recording and retrieving the result require a connection to the server. The server processes the video.

Initial tests use side-view recordings of one person. The current analysis module requires a choice of which leg to track. The team has yet to decide how the app will select the leg, which devices and codecs it will support and how long a recording may be.

### b. Performance

Upload time and processing time are measured separately. Upload time runs from the start of the file transfer until upload confirmation. Processing time runs from that confirmation until the result appears on the screen.

For each test, the team records the video duration, file size, connection speed and server configuration. The team will set performance targets based on these measurements.

### c. Reliability

Submitting a task more than once with the same ID and parameters must produce a single result. If processing fails, the app must tell the user what happened to the recording.

The team evaluates counting accuracy against manually annotated videos. For each recording, the team tracks missed repetitions, false detections and differences between the detected and annotated start and end times.

The test set must also include videos in which the tracked leg is briefly obscured or the system loses track of body landmarks. These recordings will help determine when there is too little data for an assessment. Acceptable error margins, access rules for recordings and retention periods remain open questions.

### d. Extensibility

The first planned extension is support for front-view squat videos. The app must present each repetition in the same format, with its number, time interval and feedback. Each camera view has its own set of technique errors to check for. Adding a new check must preserve repetition counting and result display for side-view recordings.
