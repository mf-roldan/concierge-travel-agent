output "agent_service_account_email" {
  description = "Least-privilege service account email for the ADK agent runtime."
  value       = google_service_account.agent_runtime.email
}

output "gemini_api_key_secret_id" {
  description = "Secret Manager resource ID for GEMINI_API_KEY."
  value       = google_secret_manager_secret.gemini_api_key.id
}
