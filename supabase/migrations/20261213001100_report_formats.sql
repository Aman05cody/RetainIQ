begin;
alter table retainiq.api_reports drop constraint api_reports_kind_check;
alter table retainiq.api_reports add constraint api_reports_kind_check
  check (kind in ('customers','predictions','analytics','churn','segments','exposure','retention','model'));
alter table retainiq.api_reports drop constraint api_reports_format_check;
alter table retainiq.api_reports add constraint api_reports_format_check check (format in ('csv','json','pdf'));
commit;
