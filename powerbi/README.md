# Power BI version

The five CSV files in `powerbi/data` are the same star schema the SQL uses.

1. In Power BI Desktop, choose **Get data > Text/CSV** and load all five files.
2. In Model view, create four one-to-many relationships from each dimension to `fact_delay`, with single-direction filters: `date_key`, `line_key`, `location_key` and `cause_key`.
3. Right-click `dim_date`, choose **Mark as date table** and pick `date`.
4. Sort `dim_date[month_name]` by `month`, and `dim_date[weekday]` by `weekday_number`.
5. Add the measures in `measures.dax`, one at a time with **New measure**.

Suggested pages:

- **Overview:** cards for Minutes Lost, Delays, Long Delay % and Minutes Lost YoY %, with a monthly line chart.
- **Root cause:** a bar chart by `cause_group` with drill-down to `description`, plus Share of Minutes %.
- **Stations:** a table by `location` with Station Rank. Filter `location_type` to Station.
- **Timing:** a matrix of weekday by hour, with a colour scale on Minutes Lost.

To check your model, Minutes Lost with no filters should be **467,368**, and Delays should be **62,175**.
