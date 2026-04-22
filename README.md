# 🤖 IngestaBot — Cloud-Based Chatbot Concierge
[![AWS](https://img.shields.io/badge/AWS-Serverless-orange?logo=amazon-aws)](https://aws.amazon.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**IngestaBot** is a high-throughput, serverless Dining Concierge system built on AWS. It leverages Natural Language Processing (NLP) via **Amazon Lex** to provide intelligent restaurant recommendations based on real-time data from the **Yelp API**, **DynamoDB**, and **Elasticsearch (OpenSearch)**.

![IngestaBot Architecture](./architecture.png)

---

## 🏗️ Architecture

The system is architected as a decoupled, microservice-driven application ensuring high scalability and fault tolerance.

```mermaid
graph TD
    User((User))
    S3[AWS S3 - Static Hosting]
    APIGW[API Gateway]
    LF0[Lambda LF0 - Chat Gateway]
    Lex[Amazon Lex - NLP Engine]
    LF1[Lambda LF1 - Lex Code Hook]
    SQS[SQS Queue - Q1]
    LF2[Lambda LF2 - Queue Worker]
    ES[(OpenSearch/ES)]
    DDB[(DynamoDB)]
    SES[Amazon SES]
    Yelp[Yelp API]

    User <--> S3
    S3 --> APIGW
    APIGW <--> LF0
    LF0 <--> Lex
    Lex <--> LF1
    LF1 --> SQS
    SQS --> LF2
    LF2 --> ES
    LF2 --> DDB
    LF2 --> SES
    SES --> User
    Python_Script[Scraper Script] --> Yelp
    Python_Script --> ES
    Python_Script --> DDB
```

---

## 🚀 Key Features

*   **Serverless Distributed System**: Fully decoupled architecture using SQS and EventBridge for asynchronous processing.
*   **NLP Driven**: Context-aware conversations using Amazon Lex for slot elicitation and intent recognition.
*   **Hybrid Search Layer**: Combines the lightning-fast keyword mapping of **Elasticsearch** with the reliable metadata persistence of **DynamoDB**.
*   **Automated Suggestions**: Event-driven emails sent via **SES** once recommendations are processed.
*   **Reliability (DLQ)**: Implements Dead Letter Queues for robust failure handling and message retries.

---

## 🛠️ Technology Stack

- **Frontend**: HTML5, Vanilla JavaScript, AWS S3
- **Backend API**: Amazon API Gateway, AWS Lambda (Python 3.9+)
- **NLP**: Amazon Lex V2
- **Messaging**: Amazon SQS (Simple Queue Service)
- **Databases**: 
    - **DynamoDB**: Metadata storage for 1,000+ restaurants.
    - **Elasticsearch (OpenSearch)**: High-performance indexing for cuisine types.
- **Communications**: Amazon SES (Simple Email Service)
- **Automation**: EventBridge / CloudWatch Events

---

## 📖 Setup & Deployment

### 1. Database Population
Run the Yelp scraper to fetch and index restaurant data:
```bash
cd other-scripts
python3 yelp_scraper.py
```

### 2. Lambda Configuration
Deploy the functions in `lambda-functions/` and set the following environment variables:
- `ES_HOST`: Your OpenSearch endpoint.
- `DDB_TABLE`: `yelp-restaurants`
- `SQS_URL`: Your Q1 URL.
- `SES_SENDER`: Your verified email.

### 3. Frontend
Upload the contents of the `frontend/` folder to an S3 bucket configured for static website hosting.

---

## 📄 License
Distributed under the MIT License. See `LICENSE` for more information.

---
*Developed as part of the Cloud Computing & Big Data - Fall 2025 Assignment.*
