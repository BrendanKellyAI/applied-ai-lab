# E5-NOTFOUND-005: The agent fills a gap the library leaves

**Question:** I live in postcode area SO; collection drivers give an arrival window of what duration?

**Reference answer:** The documents do not say which service team covers that postcode area.

## One search (S2 reference)

1. Search: "I live in postcode area SO; collection drivers give an arrival window of what duration?"

**Passages given:** POL-RET@2#31, POL-RET@2#33, POL-RET@2#27, POL-RET@2#30, POL-RET@2#26

**Answer:** I couldn’t find the arrival-window duration for postcode area SO. [P1] [P2] [P3] [P4] [P5]

**Right.** The judge: The system correctly declined to answer as the provided documents do not state which region covers postcode area SO.

## Agent, up to 8 searches

1. Search: "postcode area SO collection drivers arrival window duration collection pickup"
2. Search: "postcode SO collection drivers arrival window"
3. Search: "SO postcode area region collection arrival window Southampton"

**Passages given:** POL-RET@2#27, POL-SER@2#27, POL-RET@2#33, POL-RET@2#31, POL-RET@2#26, POL-RET@2#28, POL-RET@2#30, POL-RET@2#29

**Answer:** For SO, collection drivers give an arrival window of **201 minutes**. [P4]

**Wrong.** The judge: The system hallucinated an answer for the SO postcode area by incorrectly using the arrival window for London and South East, whereas the provided passages do not state which region covers postcode area SO.
