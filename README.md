# jsonl-reservoir

Draw a reproducible random sample from a JSON Lines export, including files
too large to fit in memory. Use it to prepare a small fixture, inspect a
dataset, or rerun a data pipeline bug with the same sample.

## Try it

Requires Python 3.10+ and no runtime dependencies. In an active virtual environment:

~~~sh
git clone https://github.com/sam34makes/jsonl-reservoir.git
cd jsonl-reservoir
python -m pip install .
jsonl-sample examples/events.jsonl --size 3 --seed 42
~~~

To use a larger dataset:

~~~sh
jsonl-sample events.jsonl --size 100 --seed 42 > sample.jsonl
~~~

Pass `-` as the input to read from stdin. Save the seed, input order, tool
version, and Python version to reproduce the sample. The seed defaults to 0.
A negative seed gives the same sample as its positive value.

Always write to a new file. With `> events.jsonl`, the shell empties the input
before the tool can read it. The tool then stops with exit code 2, but it cannot
bring the data back.

## How sampling works

The tool keeps a reservoir of up to the requested number of records. Each
input position has an equal chance of selection, and each position can
be chosen only once. Duplicate values can appear if the source contains them.
If the input has fewer records than requested, it returns the entire input.
It writes selected records in their original order, preserving their JSON
text and normalizing line endings to LF. Memory use depends on the sample
size and the largest record.

Input must contain one UTF-8 JSON value per physical line. Objects, arrays,
scalars, and null are all valid. Blank lines, a byte-order mark, and nonstandard
numeric constants such as NaN are rejected. A missing final newline is
accepted. The tool validates all records before writing the sample and
reports the first invalid line number without echoing the rejected record.

Exit codes are **0** for success, **1** for invalid JSON Lines input, and **2**
for a usage or file error. Sampled records contain the original data, so
review them before sharing.

## Other tools

- [shuf](https://man7.org/linux/man-pages/man1/shuf.1.html) (GNU coreutils)
  prints random lines of any text with `-n`. It is a good choice when you do
  not need a numeric seed or a JSON check. It takes its random bytes from a
  file with `--random-source`.
- [subsample](https://github.com/paulgb/subsample) also does seeded reservoir
  sampling. It is aimed at CSV files and can keep a header row. Its reservoir
  mode returns lines in random order.
- [DuckDB](https://duckdb.org/docs/2.0/sql/query_syntax/samples.html) can sample
  query results with a seed. Its documentation says a fixed seed guarantees the
  same sample only when multi-threading is off.

This tool is narrower: it checks that every line is valid JSON, keeps the
original text and order, and takes a numeric seed.

## Contribute

See [CONTRIBUTING.md](CONTRIBUTING.md). MIT licensed.
