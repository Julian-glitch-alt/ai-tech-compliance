---
doc_id: VENDOR-ARCH
title: System Architecture and AI Processing
date: 2026-11-15
last_reviewed: 2026-11-15
scope: Aster Scribe production workspace and AI features
---
## §1 Workspace architecture
Aster Scribe is a hosted meeting-notes service. Users upload recordings or connect an online meeting, then receive a transcript and an AI-generated summary. The production workspace uses logically separated customer accounts. Recordings, transcripts, and notes for EU customers are stored by default in Cirrus Host's eu-west-1 region in Ireland.

## §2 Encryption
Customer recordings, transcripts, notes, and summaries are encrypted at rest using AES-256. Data in transit between users and the Aster Scribe service is encrypted using TLS 1.2 or higher. Internal production service traffic is also encrypted. Encryption keys are managed by the cloud key-management service.

## §3 AI model processing
Aster Scribe sends meeting audio, transcript text, and summary instructions to Nuvora AI for transcription and meeting-summary inference. Nuvora AI processes those inference requests in its us-east-1 region in the United States. Nuvora AI retains inference inputs and outputs for 30 days for abuse monitoring before deletion. The AI pipeline is separate from the EU storage location for workspace records.

## §4 Summary distribution
After processing, a meeting summary is automatically shared with participants listed on the meeting invitation. Workspace administrators can disable automatic sharing for their own workspace. The AI feature launched on 15 February 2026 and uses a separate processing pipeline from manual note editing.
