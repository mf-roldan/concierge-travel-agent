variable "project_id" {
  description = "Google Cloud Project ID where the ADK agent resources are provisioned."
  type        = string
}

variable "region" {
  description = "Default Google Cloud region for Vertex AI Agent Engine and Cloud Run."
  type        = string
  default     = "us-central1"
}

variable "agent_name" {
  description = "Base name for the Concierge Travel Agent service account and resources."
  type        = string
  default     = "concierge-travel-agent"
}
