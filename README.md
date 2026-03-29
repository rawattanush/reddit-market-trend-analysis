# Reddit Market Trend Analysis Pipeline

## Overview
This project focuses on building a modular data pipeline to analyze finance-related discussions on Reddit and identify emerging market trends. The system processes posts and extracts meaningful signals such as engagement dynamics and evolving narratives to generate structured insights.

## Key Features
- Automated collection of Reddit posts from finance-related subreddits  
- Engagement tracking (upvotes, comments, temporal changes)  
- Detection of emerging discussions using momentum-based analysis  
- Clustering of related posts into coherent narratives  
- Structured insight extraction using local language models  
- Persistent data storage using SQLite  

## Tech Stack
- Python  
- Reddit data scraping (no official API dependency)  
- SQLite  
- NumPy, Pandas  
- Local LLM (for structured extraction and summarization)  

## System Workflow
The pipeline follows a modular architecture:

1. **Data Ingestion**  
   Collects Reddit posts and comments using a custom scraping mechanism.

2. **Preprocessing**  
   Cleans and structures raw data for analysis.

3. **Engagement Analysis**  
   Tracks post engagement over time and computes changes in activity.

4. **Trend Detection**  
   Identifies rapidly growing discussions based on engagement dynamics.

5. **Clustering**  
   Groups related posts into meaningful topic clusters.

6. **Insight Extraction**  
   Uses a local language model to generate structured summaries.

7. **Storage**  
   Stores processed data and outputs in a SQLite database.

## Architecture Overview
The system is designed as a modular pipeline for extracting and analyzing market-related discussions from Reddit, focusing on identifying emerging trends through engagement dynamics and structured reasoning.

### Data Ingestion
- Custom scraping pipeline to collect Reddit posts and comments without relying on paid APIs  
- Structured storage using SQLite to maintain relationships between posts, comments, and narratives  

### Momentum Analysis
- Implements delta tracking to measure changes in post engagement over time  
- Calculates velocity and acceleration of discussions to distinguish between stable topics and rapidly emerging trends  

### Intelligence Layer
- Uses a locally hosted language model to extract structured insights from textual data  
- Focuses on deterministic extraction rather than generative responses  
- Includes safeguards to handle inconsistent outputs and ensure pipeline stability  

### System Design
- Modular pipeline enabling independent processing stages  
- Designed for local execution with emphasis on efficiency and resource constraints  

## Use Case
The system is designed to identify early signals in financial discussions, enabling better understanding of market sentiment and emerging narratives.

## Project Status
Work in progress — actively refining data processing, trend detection, and summarization components.

## Future Improvements
- Improved clustering and topic modeling techniques  
- Enhanced real-time data processing  
- Selective image-based analysis for visual financial data  
- Automated summarization pipelines for daily insights  
- Integration with conversational or agent-based interfaces  

## Author
[Your Name]
