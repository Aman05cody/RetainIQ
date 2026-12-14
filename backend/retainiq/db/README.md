# Database integration

The data and analytics migrations live in the repository's `supabase/migrations/` directory. The benchmark adapter lives in `retainiq/data/database.py`. Place future request-scoped workspace adapters here and keep request transactions and tenant context scoped together.
