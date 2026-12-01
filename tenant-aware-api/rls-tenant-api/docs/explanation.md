1. The application filter (WHERE tenant_id = ...) depends on every developer remembering it in every query.
2. RLS moves the rule into the database, so a forgotten filter, a buggy endpoint or a raw SQL query still cannot see other tenants' rows.
3. Even if the app layer is wrong, the database refuses to return or write rows that belong to another tenant.
4. So the app filter is the first line of defence and RLS is the second, which limits the damage of a single coding mistake.