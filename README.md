# DOCX to PDF Converter Microservice

A production-ready microservice for converting DOCX files to PDF using FastAPI and LibreOffice headless.

## Features

- REST API endpoint for DOCX to PDF conversion
- Dockerized deployment with LibreOffice headless
- Automatic temporary file cleanup
- Proper error handling and logging
- UUID-based file naming to prevent collisions
- Timeout protection (30 seconds)
- Concurrent request handling
- Health check endpoint

## Project Structure

