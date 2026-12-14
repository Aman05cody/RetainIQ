begin;
create index api_predictions_recent_model
  on retainiq.api_predictions(organization_id, model_version, created_at desc, id desc);
commit;
