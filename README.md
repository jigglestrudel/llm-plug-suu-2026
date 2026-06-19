# LLM-Plug Demonstration of LLM Plugin Usage

# 1. Introduction

The aim of this project is to demonstrate the usage of Large Language Model (LLM) functionalities within the Grafana environment using the Grafana LLM App Plugin.

The project focuses on showing how integration with a language model (e.g., via the OpenAI API) can support observability data analysis, dashboard interpretation, and decision-making based on data.

As part of the project, a demonstration environment will be prepared to enable:
- configuration of the Grafana LLM Plugin,
- integration with an LLM service,
- presentation of a practical use-case scenario.

The project is classified as a demonstration project (Project Type 4), meaning that the main outcome will be a working demo along with documentation and analysis of the results.

# 2. Theoretical background / technology stack

## 2.1 Grafana and observability

Grafana is a platform used for data visualization, system monitoring, and analysis of metrics and logs. It is widely used in the field of observability, where it enables:
- monitoring of system states,
- analysis of metrics and logs,
- visualization of data through dashboards,
- support for troubleshooting and diagnostics.

## 2.2 Large Language Models (LLM)

Large Language Models (LLMs) are artificial intelligence models capable of processing and generating text. They can be used for:
- generating summaries,
- interpreting data,
- answering user questions,
- supporting analysis and decision-making.

In the context of observability, LLMs can assist in interpreting data, detecting anomalies, and suggesting possible causes of system issues.

## 2.3 Grafana LLM App Plugin

The Grafana LLM App Plugin enables integration of Grafana with LLM-based services. It centralizes access to LLM functionalities and simplifies interaction with language models.

LLM features are not enabled by default and require:
- plugin activation,
- configuration of the integration,
- approval of limited data sharing with the OpenAI API.

## 2.4 OpenAI API

The OpenAI API is an external service that provides access to language models. In this project, it will serve as the backend for LLM functionalities.

## 2.5 Proposed technology stack

The project will use the following technologies:
- Grafana / Grafana Cloud,
- Grafana LLM App Plugin,
- OpenAI API,
- sample data source (e.g., test metrics),
- Docker (optional, for environment setup),
- GitHub (project repository).

# 3. Case study concept description

## 3.1 Objective of the demonstration

The objective of the demonstration is to show how LLM-based functionalities in Grafana can support data analysis and dashboard interpretation.

The demo aims to answer the following questions:
- how to configure the Grafana LLM Plugin,
- how to connect it to the OpenAI API,
- how LLM can be used in practice for data analysis,
- what benefits this approach provides.

## 3.2 Demonstration scenario

The planned demonstration scenario includes:

1. Launching the Grafana environment.
2. Configuring the Grafana LLM Plugin.
3. Connecting to the OpenAI API.
4. Preparing a dashboard with sample data.
5. Executing LLM-based queries (e.g., summarizing or analyzing data).
6. Interpreting the obtained results.

## 3.3 Example use cases

The demonstration will include the following use cases:
- generating a summary of a dashboard,
- identifying anomalies in the data,
- explaining changes in metrics,
- suggesting possible corrective actions.

## 3.4 Expected outcome

The expected result of the project is a working demo where a user can utilize LLM to analyze data within Grafana.

Additionally, the project will include documentation describing the architecture, configuration, demonstration process, and results.

# 4. Case study high level architecture

## 4.1 Architecture overview

The system architecture consists of the following components:

- user,
- Grafana user interface (Grafana UI),
- Grafana LLM Plugin,
- OpenAI API,
- data source.

The user interacts with Grafana through dashboards. Data is retrieved from a data source and visualized. The LLM plugin enables analysis and interpretation of data using a language model.

## 4.2 Data flow

1. Grafana retrieves data from the data source.
2. Data is displayed on a dashboard.
3. The user triggers an LLM-based function.
4. The plugin sends a request to the OpenAI API.
5. The model processes the input and generates a response.
6. The result is displayed in Grafana.

## 4.3 High-level architecture diagram

![diagram](docs/images/archDiagram1.png)

## 4.4 Notes

This section presents the conceptual architecture. The implemented Docker Compose architecture is described in detail in section 5.

## 5. Detailed architecture

The implemented demo environment is based on Docker Compose and consists of four main services: `llm-chatbot`, `prometheus`, `grafana`, and the optional `load-generator`. The current detailed architecture is shown below.

![Detailed architecture](docs/images/detailedArch.png)

The `llm-chatbot` service is a FastAPI application built from the `./chatbot` directory. It exposes a `/chat` endpoint for user or generated prompts, a `/models` endpoint for available provider information, and a `/metrics` endpoint with Prometheus-compatible observability metrics. The chatbot can run in a local mock mode or call an external LLM provider.

Prometheus runs as a separate container and scrapes the chatbot metrics endpoint every 5 seconds using the configuration mounted from `./prometheus/prometheus.yml`. Grafana is provisioned with Prometheus as the default datasource using `./grafana/provisioning/datasources/datasource.yml`. Grafana also installs the `grafana-llm-app` plugin and can connect to an OpenAI-compatible or Azure OpenAI endpoint through environment variables.

The optional `load-generator` service belongs to the Docker Compose `load` profile. It periodically sends `/chat` requests to the chatbot in order to produce realistic request, latency, error, and token metrics for Prometheus and Grafana dashboards.

The main data flow is:

1. A user or the load generator sends a request to `llm-chatbot`.
2. The chatbot either returns a mock response or forwards the prompt to a configured LLM provider.
3. The chatbot exposes request counts, latency histograms, error counts, token counters, and in-flight request gauges on `/metrics`.
4. Prometheus scrapes `llm-chatbot:8000/metrics`.
5. Grafana reads metrics from Prometheus through the provisioned datasource.
6. The Grafana LLM plugin can call the configured external LLM endpoint to support dashboard analysis.

## 6. Environment configuration

Runtime configuration is handled through Docker Compose environment variables. The repository contains `.env.example`, which should be copied to `.env` for local runs. Real API keys should be stored only in the local `.env` file and should not be committed.

The most important configuration groups are:

- service ports: `PROMETHEUS_HOST_PORT`, `CHATBOT_HOST_PORT`, and Grafana port `3000`,
- chatbot provider selection: `LLM_PROVIDER`, `LLM_MODEL`, `LLM_MAX_TOKENS`, and `LLM_SYSTEM_PROMPT`,
- provider credentials: `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, or generic `LLM_API_KEY`,
- provider endpoints: `ANTHROPIC_API_URL`, `OPENAI_API_URL`, `GEMINI_API_URL`, or generic `LLM_API_URL`,
- load generator settings: `LOAD_INTERVAL_SECONDS`, `LOAD_PROMPT_MODE`, `LOAD_RANDOM_TEXT_*`, and `LOAD_PROMPTS`,
- Grafana LLM plugin settings: `GF_INSTALL_PLUGINS`, `GF_LLM_PLUGIN_PROVIDER`, `GF_LLM_PLUGIN_OPENAI_API_KEY`, and `GF_LLM_PLUGIN_OPENAI_URL`.

By default, the chatbot uses `LLM_PROVIDER=mock`, so the demo can be started without external credentials. To use a real model, the provider and corresponding API key must be configured in `.env`.

## 7. Installation

The detailed launch instructions are maintained in the repository `startup.md`. In short, the local environment requires Docker and Docker Compose. The recommended setup flow is:

1. Copy `.env.example` to `.env`.
2. Adjust ports and API keys if needed.
3. Start the stack with Docker Compose.
4. Open Grafana, Prometheus, or the chatbot API in the browser.

The `startup.md` contains the exact commands for starting the base stack, starting the optional load generator profile, testing the chatbot endpoint, and stopping the containers.

## 8. Demo deployment

The base demo is deployed locally with Docker Compose. It starts the chatbot, Prometheus, and Grafana containers. The optional load generator can be enabled with the `load` profile when continuous traffic is needed for dashboards and metric analysis.

After deployment, the available endpoints are:

- Chatbot API: `http://localhost:8000`,
- Chatbot metrics: `http://localhost:8000/metrics`,
- Prometheus UI: `http://localhost:9090`,
- Grafana UI: `http://localhost:3000`.

Grafana uses Docker volumes for persistent data and installed plugins. Prometheus configuration and Grafana datasource provisioning are mounted from the repository, so these files can be versioned and reviewed together with the application code.

## 9. Demo description

The demonstration shows how LLM functionality can be connected with observability tooling. The chatbot receives natural language prompts and exposes operational metrics for each request. Prometheus collects these metrics, while Grafana visualizes them and can use the LLM plugin to support interpretation.

A typical demo scenario is:

1. Start the stack according to the start-up instructions.
![](docs/images/stack.png)
2. Send a manual request to the chatbot or start the load generator. (Image below)
![](docs/images/chatbot.png)
3. Open Grafana and inspect the LLM Plug configuration. (Image below)
![](docs/images/grafanallmplug.png)
4. Use the Grafana LLM plugin with a configured external LLM endpoint to assist with analysis.
![](docs/images/aioptions.png)
![](docs/images/generated_ai.png)
![](docs/images/aidashboard.png)



## 10. Summary

The project provides a working local demonstration of LLM-assisted observability in Grafana. The environment combines a metric-emitting chatbot service, Prometheus scraping, Grafana visualization, and optional generated traffic. The architecture can be started without external credentials in mock mode, while real LLM integrations can be enabled through environment variables.

## 11. References

- Project raport: `../README.md`
- Project start-up instruction: `../startup.md`
- Docker Compose configuration: `../docker-compose.yml`
- Prometheus configuration: `../prometheus/prometheus.yml`
- Grafana datasource provisioning: `../grafana/provisioning/datasources/datasource.yml`
- Grafana LLM App Plugin documentation
- Prometheus documentation
- Docker Compose documentation
