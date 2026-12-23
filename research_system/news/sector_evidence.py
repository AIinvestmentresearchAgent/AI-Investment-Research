"""Additional unambiguous business terms for the current assessment framework."""

from research_system.news.sectors import SECTORS

ADDITIONS = {
    "Information Technology": ("enterprise software", "software vendor|software vendors", "semiconductor equipment", "computer hardware"),
    "Healthcare": ("drugmaker|drugmakers", "clinical research", "biotechnology", "medical research"),
    "Financials": ("investment adviser|investment advisers|investment advisor|investment advisors",
                   "broker-dealer|broker-dealers", "bank capital|bank holding company", "stock exchange|stock exchanges"),
    "Industrials": ("industrial goods", "rail freight", "aircraft manufacturer|aircraft manufacturers",
                    "industrial automation", "defense contractor|defense contractors"),
    "Energy": ("diesel exports|diesel flows", "fuel exports|fuel imports", "oil shipments|oil flows",
               "oil producers|oil producer", "transportation fuels|transport fuels"),
    "Utilities": ("electricity transmission", "power utilities", "regulated utility|regulated utilities"),
    "Materials": ("mining companies", "steelmakers|steelmaker", "chemical producers", "copper miners"),
    "Consumer Staples": ("food manufacturers|food manufacturer", "household staples", "packaged foods"),
    "Consumer Discretionary": ("consumer discretionary", "vehicle manufacturers", "department stores", "travel industry"),
    "Real Estate": ("mortgage REIT|mortgage REITs", "property developer|property developers", "office property"),
    "Communication Services": ("telecom operators|telecom operator", "wireless carriers", "broadcast networks"),
}

TERMS = {name: (*terms, *ADDITIONS.get(name, ())) for name, terms in SECTORS.items()}
