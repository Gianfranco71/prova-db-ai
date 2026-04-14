# prova-db-ai

Local Natural Language to SQL assistant built with FastAPI, SQLite and Ollama (Mistral).

This project demonstrates how to query a relational database using plain English instead of writing SQL manually. It runs fully locally and does not require any cloud services.

Example questions:

- show all products
- top 3 customers
- products starting with D
- total price of desk lamp and python book


## Architecture

User question (plain English)
        ↓
Schema introspection (SQLite)
        ↓
LLM prompt enrichment (tables + columns + sample rows)
        ↓
Mistral via Ollama
        ↓
SQL generation
        ↓
SQL validation (SELECT only)
        ↓
Query execution
        ↓
Results returned in UI


## Tech stack

Python  
FastAPI  
SQLite  
Ollama  
Mistral LLM  
Jinja2  


## Features

Schema auto-discovery from database

Foreign key detection

Sample data injection into LLM prompt

Safe SQL execution (SELECT-only protection)

Product name fuzzy matching

Prefix filtering with LIKE

Top-N detection with LIMIT

Aggregation support (SUM, COUNT, AVG)


## Project structure


prova-db-ai/
│
├── main.py
├── database.py
├── seed.py
├── requirements.txt
├── store.db
├── Templates/
│ └── index.html
└── README.md



## Installation

Clone repository


git clone https://github.com/Gianfranco71/prova-db-ai.git

cd prova-db-ai


Create virtual environment


python3 -m venv .venv
source .venv/bin/activate


Install dependencies


pip install -r requirements.txt


Install Ollama

https://ollama.com

Download model


ollama pull mistral



## Run application

Start server


uvicorn main:app --reload


Open browser


http://127.0.0.1:8000



## Example queries supported

show all products  
list customers  
cheap products  
expensive products  
products starting with D  
top 3 customers  
total price of desk lamp and python book  


## Safety model

The system validates generated SQL before execution.

Allowed:

SELECT

Blocked:

INSERT  
UPDATE  
DELETE  
DROP  
ALTER  
TRUNCATE  


## Future improvements

Add PostgreSQL support

Add query explanation mode

Add schema caching

Add authentication layer

Add API usage logging

Add vector semantic retrieval for schema context


## Purpose

This repository is a production-style prototype of a Natural Language Data Interface (NLDI) that enables non-technical users to interact with structured data using conversational queries.