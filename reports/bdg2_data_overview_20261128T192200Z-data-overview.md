# BDG2 data overview

The downloaded subset has three complementary files. `electricity_cleaned.csv`
is a wide hourly table: one timestamp column and one column per electricity
meter/building. `metadata.csv` maps those building identifiers to sites,
timezones, floor area, and primary-use categories. `weather.csv` is a long
hourly table keyed by timestamp and site, with air and dew temperature, cloud
cover, precipitation, pressure, wind direction, and wind speed. Electricity is
reported as hourly kWh. Source timestamps run from
2016-01-01T00:00:00 through 2017-12-31T23:00:00.

There are 1,578 electricity columns covering
19 metadata sites. Across the complete source table,
5.4% of electricity cells are missing;
the corresponding 2016 development-only rate is
6.2%. Weather covers
19 sites, with an overall numeric missing rate of
24.6%. Missingness and local-clock/DST
handling therefore need explicit eligibility rules before modeling.

The representative summer plot uses Hog_education_Janell at
Hog because it has the largest 2016 summer 99th-percentile
load among buildings with at least 90% coverage, and
Hog_office_Lavon at Hog because it has the sharpest
summer peak relative to its own annual median. Their summer 99th-percentile
loads are 6957.2 and
1578.5 kWh, respectively. By the median building-level
peak ratio, the strongest summer-peaking sites are Lamb (4.26x), Wolf (2.44x), Rat (2.11x). These are
descriptive screening results, not frozen eligibility or proxy-event choices.

The daily-peak histogram shows that building scale varies by orders of
magnitude, so raw pooled errors would let the largest meters dominate. The
month-by-hour heatmap therefore normalizes each sufficiently complete building
by its own 2016 mean before taking a fleet median. It reveals the typical
intraday and seasonal shape without inspecting 2017 model performance.
