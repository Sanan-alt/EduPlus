# Requirements Mapping

Based on the supplied **Student Performance Analytics System — Complete eProject Guide**.

| Guide requirement | Flask final implementation |
|---|---|
| Student / Faculty / Admin users | Session login and role-based routes |
| Hybrid SQL + MongoDB | SQL Server for structured records; MongoDB for Feedback/Logs |
| Five core SQL tables | Faculty, Students, Subjects, Attendance, Marks in `schema.sql` |
| Login system | `/login`, role-specific credentials, logout |
| Student management | Add/search/delete; database CRUD layer |
| Attendance management | Entry, validation, percentage analytics, low-performance risk signal |
| Marks & assessment | Internal/Assignment/Final entry and validation |
| Assignment tracking | Assignment records + submission-rate calculation |
| CSV/Excel import | `/import` with Pandas/read_excel/read_csv |
| Data processing | Pandas/NumPy-compatible transformations and missing-value handling |
| Analytics/reports | Dashboard metrics, risk table, charts, CSV export |
| Machine learning | Scikit-learn Random Forest risk classifier |
| Dashboard | Flask/Jinja dashboard with Matplotlib/Seaborn images |
| Alerts/recommendations | Risk categories and warning dashboard; recommendations can be expanded from these rules |
| Admin panel | Faculty/Subject management and protected admin routes |
| Feedback/support | MongoDB Feedback collection and protected display for staff |
| Documentation/install | README + this mapping + RUN_SPAS.bat |
| Test data | Setup script seeds demo data if database is empty |

## Deliberate Flask conversion
The guide permits **Flask or Streamlit** for the presentation layer. This project uses Flask as requested, while retaining the guide's required data/analytics/ML technologies.
