# Phase 1A.1: source profiling report

Profiled owner-provided Statistics Canada table 32-10-0359-01 archive; this is one snapshot, not evidence of cross-snapshot stability. The machine-readable result is kept locally at `data/statcan/32100359/profile.json` (Git-ignored). Reproduce with `python tools/profiling/profile_statcan.py data/statcan/32100359/32100359-eng.zip --format json > data/statcan/32100359/profile.json`. The tool reads the archive without modifying or extracting it; exact distinct and duplicate calculations use temporary SQLite storage. It reports at most 500 frequent values per column in JSON, with a truncation flag and exact distinct counts. Numeric ranges are source-reported values, not scaled or normalized.

## Provenance and archive

The owner supplied the file; no retrieval HTTP headers or independently recorded retrieval timestamp were available. Local file modification time and ZIP member timestamps are not proof of retrieval or source release time. Original archive size **5,198,362 bytes**; SHA-256 **f5a4d710ea7dc788ec8b23244334b0cfc807925004b87f6620a4a051de2ef80e**. `git check-ignore` confirms `data/` exclusion. Before and after profiling the checksum was unchanged. ZIP members, compressed/uncompressed bytes: data `32100359.csv` 5,193,373 / 60,905,800; metadata `32100359_MetaData.csv` 4,717 / 15,343. Both have a UTF-8 BOM; bytes decode as UTF-8. Both members were read to EOF and CRC verified. ZIP path/member/count/size/compression checks passed; no extraction. ZIP internal member timestamps 2026-12-04 09:52:16 and 09:52:18 are archive metadata with no timezone or verified retrieval meaning.

The data CSV uses commas and double-quote quoting and is strictly parsable; metadata has sectioned, variable-width records. Metadata strict CSV parsing fails at line 149: a note includes unescaped double quotes around a crop name. Its lenient profile yields 167 records including eight blanks, but malformed quoted note contents are not reliable under generic lenient parsing. Review exact bytes and resolve parsing before using notes as automated authoritative metadata. The metadata sections include cube details, dimensions, members, symbol legend, survey and notes. Initial metadata header has 10 fields while its first data row has 11; this is another structural irregularity, not a reason to discard fields.

## Data records

Header in exact order:

`REF_DATE`, `GEO`, `DGUID`, `Harvest disposition`, `Type of crop`, `UOM`, `UOM_ID`, `SCALAR_FACTOR`, `SCALAR_ID`, `VECTOR`, `COORDINATE`, `VALUE`, `STATUS`, `SYMBOL`, `TERMINATED`, `DECIMALS`

Total **393,199**; exact duplicate excess rows **0**; REF_DATE 1908–2027, all 393,199 match `YYYY` (120 distinct). The latest 2027 has 44 rows: 32 numeric, 12 F/blank; this is source reference data, not a publication-time inference.

| Column | Distinct including blank | Blank |
| --- | ---: | ---: |
| REF_DATE | 120 | 0 |
| GEO | 15 | 0 |
| DGUID | 13 | 61,391 |
| Harvest disposition | 20 | 0 |
| Type of crop | 49 | 0 |
| UOM | 18 | 0 |
| UOM_ID | 18 | 0 |
| SCALAR_FACTOR | 3 | 0 |
| SCALAR_ID | 3 | 0 |
| VECTOR | 5,231 | 0 |
| COORDINATE | 5,231 | 0 |
| VALUE | 37,880 | 190,953 |
| STATUS | 4 | 202,246 |
| SYMBOL | 2 | 392,050 |
| TERMINATED | 2 | 251,580 |
| DECIMALS | 3 | 0 |

Inferred data types: identifiers and dimensions are text, including numeric-looking IDs; REF_DATE is annual text in this file; VALUE is decimal or blank; DECIMALS is integer-like text; status/symbol/terminated are nullable source code text. No schema type, cross-snapshot stability, or external crop classification is assumed.

**GEO** (15 distinct, counts): Alberta: 39,081; British Columbia: 24,121; Canada: 43,489; East: 16,056; Manitoba: 39,493; Maritime provinces: 14,192; New Brunswick: 18,608; Newfoundland and Labrador: 3,941; Nova Scotia: 19,227; Ontario: 26,381; Prairie provinces: 34,593; Prince Edward Island: 17,913; Quebec: 25,617; Saskatchewan: 39,344; West: 31,143.

**Type of crop** (49 distinct, counts): Barley: 16,312; Beans, all dry (white and coloured): 12,107; Beans, dry coloured: 7,856; Beans, dry white: 7,856; Borage seed: 1,792; Buckwheat: 8,946; Canary seed: 6,088; Canola (rapeseed): 11,702; Caraway seed: 1,792; Chick peas: 5,208; Coriander seed: 1,792; Corn for grain: 13,732; Corn for silage: 16,128; Faba beans: 7,418; Flaxseed: 10,332; Hemp: 933; Lentils: 6,560; Mixed grains: 16,292; Mustard seed: 6,782; Oats: 16,312; Peas, dry: 12,205; Rye, all: 15,308; Rye, all including fall rye remaining: 2,404; Rye, fall remaining: 13,948; Rye, fall seeded in previous fall: 3,088; Rye, spring: 5,248; Safflower: 3,584; Soybeans: 11,908; Sugar beets: 8,382; Summerfallow: 1,742; Sunflower seed: 6,806; Tame hay: 17,310; Triticale: 6,088; Wheat, Canada Eastern Red Spring (CERS): 704; Wheat, Canada Northern Hard Red (CNHR): 944; Wheat, Canada Prairie Spring Red (CPSR) and Canada Prairie Spring White (CPSW): 6,968; Wheat, Canada Western Extra Strong (CWES): 6,968; Wheat, Canada Western Hard White Spring (CWHWS): 944; Wheat, Canada Western Red Spring (CWRS): 6,968; Wheat, Canada Western Soft White Spring (CWSWS): 6,960; Wheat, Canada Western Special Purpose (CWSP): 418; Wheat, all: 16,312; Wheat, all excluding durum wheat: 13,144; Wheat, all including winter wheat remaining: 3,288; Wheat, durum: 6,576; Wheat, other spring: 6,968; Wheat, spring: 14,750; Wheat, winter remaining: 14,016; Wheat, winter seeded in fall: 3,310.

**Harvest disposition** (20 distinct, counts): Average farm price (dollars per bushel): 7,707; Average farm price (dollars per hundredweight): 601; Average farm price (dollars per pound): 522; Average farm price (dollars per ton): 2,355; Average farm price (dollars per tonne): 21,342; Average yield (bushels per acre): 28,379; Average yield (hundredweight per acre): 4,147; Average yield (kilograms per hectare): 42,685; Average yield (pounds per acre): 4,914; Average yield (tons per acre): 4,268; Harvested area (acres): 41,586; Harvested area (hectares): 41,589; Production (bushels): 28,375; Production (hundredweight): 4,147; Production (metric tonnes): 42,687; Production (pounds): 4,933; Production (tons): 4,268; Seeded area (acres): 48,599; Seeded area (hectares): 49,601; Total farm value (dollars): 10,494.

**UOM** (18 distinct, counts): Acres: 90,185; Bushels: 28,375; Bushels per acre: 28,379; Dollars: 10,494; Dollars per bushel: 7,707; Dollars per hundredweight: 601; Dollars per pound: 522; Dollars per ton: 2,355; Dollars per tonne: 21,342; Hectares: 91,190; Hundredweight: 4,147; Hundredweight per acre: 4,147; Kilograms per hectare: 42,685; Metric tonnes: 42,687; Pounds: 4,933; Pounds per acre: 4,914; Tons: 4,268; Tons per acre: 4,268.

**SCALAR_FACTOR** (3 distinct, counts): tens: 300; thousands: 51,124; units: 341,775.

**SCALAR_ID** (3 distinct, counts): 0: 341,775; 1: 300; 3: 51,124.

**DECIMALS** (3 distinct, counts): 0: 343,000; 1: 32,524; 2: 17,675.

**STATUS** (4 distinct, counts): [blank]: 202,246; ..: 185,837; F: 3,718; x: 1,398.

**SYMBOL** (2 distinct, counts): [blank]: 392,050; r: 1,149.

**TERMINATED** (2 distinct, counts): [blank]: 251,580; t: 141,619.

DGUID has 61,391 blanks and 12 nonblank identifiers; therefore it is not a universal geography identity. There are 15 geography labels, 49 crop labels, 20 disposition labels, 18 unit labels, 5,231 vector IDs and 5,231 coordinates. For a full listing and counts see the ignored JSON output. The metadata member section contains 15 geography, 20 disposition and 49 crop members with IDs scoped to their respective dimensions. A separate streaming check matched every record's three coordinate components to the metadata member ID and matching label: zero mismatches. This confirms this snapshot only.

## Values and identity

Blank VALUE **190,953**; actual numeric zero **15,483**; negative **0**; failed finite Decimal parses **0**. Status/value combinations:

| STATUS | SYMBOL | Has VALUE | Rows |
| --- | --- | --- | ---: |
| (blank) | (blank) | yes | 201,193 |
| (blank) | r | yes | 1,053 |
| .. | (blank) | no | 185,837 |
| F | (blank) | no | 3,667 |
| F | r | no | 51 |
| x | (blank) | no | 1,353 |
| x | r | no | 45 |

According to the archive's own symbol legend, `..` means unavailable for a particular reference period; `F` means too unreliable to publish; `x` is confidentiality suppression; `r` is revised and `t` terminated. `r` occurs alongside F or x as well as with values: do not require a revised row to be numeric. `p` (preliminary) is in the legend but not observed in the data SYMBOL; estimates can exist without a row-level preliminary flag. Neither blank status nor a numeric zero should be treated as a missing observation. The separate TERMINATED flag appears on 141,619 records and does not itself mean value absent. Consult source notes and metadata before interpreting status or estimation methodology.

**Candidate keys:** VECTOR/REF_DATE and COORDINATE/REF_DATE each have zero missing components, zero duplicate keys, zero excess records and zero conflicting keys. Vectors/coordinates are one-to-one; within each vector there are zero changes in observed dimension tuple, unit, scalar or decimals. These are measured within this snapshot; no cross-snapshot identity guarantee follows. The proposed source-grain is vector × reference period, scoped by dataset and immutable snapshot/processing generation. Reject ambiguous mappings rather than silently generate a replacement identity.

## Numeric ranges by source measure, unit and scalar

Values below are raw published values. The scalar factor has not been applied. Published decimal precision and observed fractional places can differ; both are retained. Different groups must not be compared or summed without a verified interpretation.

| Measure | Unit | Scalar | Numeric rows | Min | Max | Max fractional places | DECIMALS values |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| Average farm price (dollars per bushel) | Dollars per bushel (104) | units (0) | 7,485 | 0.00 | 9.56 | 2 | 2 |
| Average farm price (dollars per hundredweight) | Dollars per hundredweight (108) | units (0) | 369 | 0.00 | 30.71 | 2 | 2 |
| Average farm price (dollars per pound) | Dollars per pound (119) | tens (1) | 300 | 0 | 2558 | 0 | 0 |
| Average farm price (dollars per ton) | Dollars per ton (120) | units (0) | 2,133 | 0.00 | 199.47 | 2 | 2 |
| Average farm price (dollars per tonne) | Dollars per tonne (121) | units (0) | 11,439 | 0 | 677 | 2 | 0, 2 |
| Average yield (bushels per acre) | Bushels per acre (43) | units (0) | 15,797 | 0.0 | 185.0 | 1 | 1 |
| Average yield (hundredweight per acre) | Hundredweight per acre (158) | units (0) | 1,219 | 0.0 | 46.9 | 1 | 1 |
| Average yield (kilograms per hectare) | Kilograms per hectare (193) | units (0) | 21,946 | 0 | 90439 | 0 | 0 |
| Average yield (pounds per acre) | Pounds per acre (256) | units (0) | 1,226 | 0 | 2558 | 0 | 0 |
| Average yield (tons per acre) | Tons per acre (293) | units (0) | 3,325 | 0.00 | 40.34 | 2 | 2 |
| Harvested area (acres) | Acres (28) | units (0) | 15,293 | 0 | 35166000 | 0 | 0 |
| Harvested area (hectares) | Hectares (149) | units (0) | 15,500 | 0 | 14231100 | 0 | 0 |
| Production (bushels) | Bushels (42) | thousands (3) | 16,474 | 0 | 1490398 | 0 | 0 |
| Production (hundredweight) | Hundredweight (155) | thousands (3) | 1,373 | 0 | 10798 | 0 | 0 |
| Production (metric tonnes) | Metric tonnes (214) | units (0) | 23,094 | 0 | 40561984 | 0 | 0 |
| Production (pounds) | Pounds (254) | thousands (3) | 1,503 | 0 | 7414627 | 0 | 0 |
| Production (tons) | Tons (291) | thousands (3) | 2,799 | 0 | 35960 | 0 | 0 |
| Production (tons) | Tons (291) | units (0) | 582 | 0 | 1592715 | 0 | 0 |
| Seeded area (acres) | Acres (28) | units (0) | 24,956 | 0 | 36900000 | 0 | 0 |
| Seeded area (hectares) | Hectares (149) | units (0) | 25,161 | 0 | 14933000 | 0 | 0 |
| Total farm value (dollars) | Dollars (81) | thousands (3) | 10,272 | 0 | 4654194 | 0 | 0 |

## Representative source records

The first three full parsed records, with blanks preserved:

```json
[
  {
    "COORDINATE": "1.1.6",
    "DECIMALS": "0",
    "DGUID": "2021A000011124",
    "GEO": "Canada",
    "Harvest disposition": "Seeded area (acres)",
    "REF_DATE": "1908",
    "SCALAR_FACTOR": "units",
    "SCALAR_ID": "0",
    "STATUS": "",
    "SYMBOL": "",
    "TERMINATED": "",
    "Type of crop": "Barley",
    "UOM": "Acres",
    "UOM_ID": "28",
    "VALUE": "1745700",
    "VECTOR": "v46457"
  },
  {
    "COORDINATE": "1.1.39",
    "DECIMALS": "0",
    "DGUID": "2021A000011124",
    "GEO": "Canada",
    "Harvest disposition": "Seeded area (acres)",
    "REF_DATE": "1908",
    "SCALAR_FACTOR": "units",
    "SCALAR_ID": "0",
    "STATUS": "",
    "SYMBOL": "",
    "TERMINATED": "",
    "Type of crop": "Beans, all dry (white and coloured)",
    "UOM": "Acres",
    "UOM_ID": "28",
    "VALUE": "59900",
    "VECTOR": "v54532262"
  },
  {
    "COORDINATE": "1.1.40",
    "DECIMALS": "0",
    "DGUID": "2021A000011124",
    "GEO": "Canada",
    "Harvest disposition": "Seeded area (acres)",
    "REF_DATE": "1908",
    "SCALAR_FACTOR": "units",
    "SCALAR_ID": "0",
    "STATUS": "..",
    "SYMBOL": "",
    "TERMINATED": "",
    "Type of crop": "Beans, dry white",
    "UOM": "Acres",
    "UOM_ID": "28",
    "VALUE": "",
    "VECTOR": "v54532263"
  }
]
```

These are examples of the source file, not synthetic test fixtures. The source file and full generated JSON remain local and ignored.
