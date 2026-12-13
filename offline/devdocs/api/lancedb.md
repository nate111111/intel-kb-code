# lancedb 0.42.1: API reference for intelkb

- Package: `lancedb` version **0.42.1** (installed in the build venv; the bundle locks the same version)
- Import as: `lancedb`
- Licence: Apache Software License
- Summary: Embedded database for vector, full-text and hybrid search on Lance tables
- repository: https://github.com/lancedb/lancedb

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/lancedb/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `lancedb` | intelkb/backup.py:152, intelkb/index.py:218 |
| `lancedb.connect` | intelkb/backup.py:153 |

## Names intelkb uses

### `lancedb.connect` (function)

Source: `lancedb/__init__.py:154`.

Signature: `connect(uri: Union[str, pathlib.Path, NoneType] = None, *, api_key: Optional[str] = None, region: str = 'us-east-1', host_override: Optional[str] = None, sql_host_override: Optional[str] = None, read_consistency_interval: Optional[datetime.timedelta] = None, request_thread_pool: Union[int, concurrent.futures.thread.ThreadPoolExecutor, NoneType] = None, client_config: Union[lancedb.remote.ClientConfig, Dict[str, Any], NoneType] = None, storage_options: Optional[Dict[str, str]] = None, session: Optional[lancedb._lancedb.Session] = None, manifest_enabled: bool = False, namespace_client_impl: Optional[str] = None, namespace_client_properties: Optional[Dict[str, str]] = None, namespace_client_pushdown_operations: Optional[List[str]] = None, **kwargs: Any) -> lancedb.db.DBConnection`

```text
Connect to a LanceDB database.

Parameters
----------
uri: str or Path, optional
    The uri of the database. When ``namespace_client_impl`` is provided you may
    omit ``uri`` and connect through a namespace client instead.
api_key: str, optional
    If presented, connect to LanceDB Enterprise or LanceDB Cloud (legacy).
    Otherwise, connect to a database on file system or cloud storage.
    Can be set via environment variable `LANCEDB_API_KEY`.
    OAuth configuration is currently supported only by ``connect_async``;
    synchronous ``db://`` connections require an API key.
region: str, default "us-east-1"
    The region to use for LanceDB Cloud (legacy).
host_override: str, optional
    The URL of the LanceDB Enterprise deployment to connect to.
sql_host_override: str, optional
    The LanceDB Enterprise SQL service endpoint override. The client
    connects lazily when SQL is first executed and retains that connection.
read_consistency_interval: timedelta, default None
    The interval at which to check for updates to the table from other
    processes. If None, then consistency is not checked. For performance
    reasons, this is the default. For strong consistency, set this to
    zero seconds. Then every read will check for updates from other
    processes. As a compromise, you can set this to a non-zero timedelta
    for eventual consistency. If more than that interval has passed since
    the last check, then the table will be checked for updates. Note: this
    consistency only applies to read operations. Write operations are
    always consistent.

    Stronger consistency is not free. The smaller the interval, the more
    often each read pays the cost of checking for updates against object
    storage, raising per-read latency and cost.
client_config: ClientConfig or dict, optional
    Configuration options for the HTTP client used by ``db://`` connections.
    If a dict, then
    the keys are the attributes of the ClientConfig class. If None, then the
    default configuration is used.
storage_options: dict, optional
    Additional options for the storage backend. See available options at
    <https://docs.lancedb.com/storage/>
manifest_enabled : bool, default False
    When true for LanceDB Embedded connections, use directory namespace
    manifests as the source of truth for table metadata. Existing
    directory-listed root tables are migrated into the manifest on access.
session: Session, optional
    (For LanceDB Embedded only)
    A session to use for this connection. Sessions allow you to configure
    cache sizes for index and metadata caches, which can significantly
    impact memory use and performance. They can also be re-used across
    multiple connections to share the same cache state.
namespace_client_impl : str, optional
    When provided along with ``namespace_client_properties``, ``connect``
    returns a namespace-backed connection by delegating to
    :func:`connect_namespace`. The value identifies which namespace
    implementation to load (e.g., ``"dir"`` or ``"rest"``).
namespace_client_properties : dict, optional
    Configuration to pass to the namespace client implementation. Required
    when ``namespace_client_impl`` is set.
namespace_client_pushdown_operations : list[str], optional
    Only used when ``namespace_client_properties`` is provided. Forwards to
    :func:`connect_namespace` to control which operations are executed on the
    namespace service (e.g., ``["QueryTable", "CreateTable"]``).

Examples
--------

For a local directory, provide a path for the database:

>>> import lancedb
>>> db = lancedb.connect("~/.lancedb")

For object storage, use a URI prefix:

>>> db = lancedb.connect(  # doctest: +SKIP
...     "s3://my-bucket/lancedb",
...     storage_options={
...         "aws_access_key_id": "***",
...         "aws_secret_access_key": "***",
...         "aws_region": "us-east-1",
...     },
... )

For Azure Blob Storage, credentials can be passed directly without setting
environment variables:

>>> azure_storage_options = {
...     "account_name": "some-account",
...     "account_key": "some-key",
... }
>>> db = lancedb.connect(  # doctest: +SKIP
...     "az://my-container/my-database",
...     storage_options=azure_storage_options,
... )

For tests and temporary data, use an in-memory database:

>>> db = lancedb.connect("memory://")

In-memory databases are not persisted. Tables are dropped when the last
connection or table handle referencing them is closed.

Connect to LanceDB Enterprise or LanceDB Cloud (legacy):

>>> db = lancedb.connect("db://my_database", api_key="ldb_...",
...                      client_config={"retry_config": {"retries": 5}})

Connect to a namespace-backed database:

>>> db = lancedb.connect(namespace_client_impl="dir",
...                      namespace_client_properties={"root": "/tmp/ns"})

Returns
-------
conn : DBConnection
    A connection to a LanceDB database.
```


## Related classes (returned by the names above)

### `lancedb.db.DBConnection` (class)

Source: `lancedb/db.py:190`.

Signature: `DBConnection()`

```text
An active LanceDB connection interface.

Use [close][lancedb.db.DBConnection.close] to release the connection's
underlying resources, or use the connection as a context manager to close it
automatically when leaving the block, including when an exception is raised.

Examples
--------
>>> import lancedb
>>> with lancedb.connect("memory://") as db:
...     assert db.is_open()
>>> db.is_open()
False
```

Public members:


#### `DBConnection.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `DBConnection.alter_secret(self, name: 'str', value: 'str', *, namespace_path: 'Optional[List[str]]' = None) -> 'None'`

```text
Replace the credential behind an existing Secret.

Fails if it does not exist. Every Function bound to the Secret uses the
new value from its next job, and no new Function version is created --
which is how a rotation reaches columns pinned to a version registered
before it. LanceDB Embedded connections raise ``NotImplementedError``.
```

#### `DBConnection.cancel_job(self, job_id: 'str') -> 'bool'`

```text
Request cancellation of a server-side job by id.

Returns True if the server accepted the cancellation, False if no
such job exists. Cancelling an already-terminal job is a no-op
success.
```

#### `DBConnection.close(self) -> 'None'` (name used in intelkb)

```text
Close the connection, releasing any underlying resources.

It is safe to call this method multiple times. Database operations on a
closed connection raise ``RuntimeError: Connection is closed``.

Examples
--------
>>> import lancedb
>>> db = lancedb.connect("memory://")
>>> db.close()
>>> db.is_open()
False
```

#### `DBConnection.create_function(self, definition: 'FunctionDefinition', *, secrets: 'Optional[Sequence[EnvVarSecret]]' = None, exist_ok: 'bool' = False, namespace_path: 'Optional[List[str]]' = None, refresh_lock: 'bool' = False, progress: 'Any' = False) -> 'FunctionVersion'`

```text
Build and register a scalar Python function, then return its version.

``exist_ok=True`` returns the existing named Function version unchanged.
By default, registration retains its existing version-creation behavior.

The server builds the OCI image and registers the completed artifact.
This is the blocking counterpart of :meth:`create_function_async`.
LanceDB Embedded connections raise ``NotImplementedError``.

Parameters
----------
definition : FunctionDefinition
    A callable decorated with [function][lancedb.function].
secrets : sequence of EnvVarSecret, optional
    One [EnvVarSecret][lancedb.secrets.EnvVarSecret] per credential the
    Function needs, each naming a Secret and the environment variable
    its value arrives in. The Function's source is unchanged by this;
    it reads the variable the way it already did.
namespace_path : list of str, optional
    The namespace holding the Function. None or an empty list is the
    root namespace.
refresh_lock : bool, default False
    Ask the server to resolve a fresh environment lock instead of
    reusing the published version's lock.
progress : bool, callable, or tqdm-like object, default False
    Display lifecycle state and elapsed time, or receive structured
    snapshots through a callback. See [Job.wait][lancedb.job.Job.wait].

When the registration job resolves, each resolved-environment warning
reported by the server is emitted as a Python ``UserWarning``. Catalog
reads do not replay those registration warnings.
... (docstring cut; full text in the package source or upstream/)
```

#### `DBConnection.create_function_async(self, definition: 'FunctionDefinition', *, secrets: 'Optional[Sequence[EnvVarSecret]]' = None, exist_ok: 'bool' = False, namespace_path: 'Optional[List[str]]' = None, refresh_lock: 'bool' = False) -> 'Job[FunctionVersion]'`

```text
Submit a scalar Python function for building and registration.

``exist_ok=True`` preserves an existing named version and its metadata.
The default retains the existing version-creation behavior.

The server-side job builds the OCI image, then registers the completed
artifact. The returned job has type ``query`` and the SQL query UUID as
its ID. Waiting on it returns the immutable Function version.
LanceDB Embedded connections raise ``NotImplementedError``.

``refresh_lock`` asks the server to resolve a fresh environment lock
instead of reusing the published version's lock. Waiting on the job
emits the server's resolved-environment warnings as Python warnings;
reading the same version later does not repeat them.
```

#### `DBConnection.create_materialized_view(self, name: 'str', source: 'Optional[MaterializedViewSource]' = None, *, query: 'Optional[str]' = None, select: 'SelectArg' = None, where: 'Optional[str]' = None, limit: 'Optional[int]' = None, with_no_data: 'bool' = False, exist_ok: 'bool' = False, auto_refresh_enabled: 'Optional[bool]' = None, auto_refresh_interval_seconds: 'Optional[float]' = None, total_cpu_millis: 'Optional[int]' = None, total_memory_bytes: 'Optional[int]' = None, total_gpu_count: 'Optional[int]' = None, gpu_class: 'Optional[str]' = None, gpu_count: 'Optional[int]' = None) -> 'MaterializedView'`

```text
Define a materialized view named ``name`` over the table ``source``.

``exist_ok=True`` preserves an existing view's definition, data and
refresh settings without refreshing it. Existing names error by default.

LanceDB Embedded creation and refresh require a source build with the
``experimental-functions`` Cargo feature. Published packages leave it
disabled; LanceDB Enterprise operations remain available.

The view is populated before creation returns. Pass
``with_no_data=True`` to create only its definition and empty backing
table. The view is a normal table: it can be queried, indexed and
searched, and it appears in ``table_names``.

Parameters
----------
name: str
    The name of the view.
source: str, optional
    The name of the source table. Required when ``query`` is omitted.
query: str, optional
    The complete defining SQL query, including any GROUP BY or FROM
    Function. Mutually exclusive with ``source``, ``select``, ``where``
    and ``limit``. Supported query shapes depend on the backend.
select: list or dict, optional
    The view's columns: column names, ``(alias, SQL expression)``
    pairs, or a dict of the same. Omitting it selects every source
    column, expanded against the source schema at creation time.
where: str, optional
    SQL predicate; only matching source rows appear in the view.
limit: int, optional
    Cap the view at this many rows, in materialization order.
with_no_data: bool, default False
    Skip the initial refresh and leave the back
... (docstring cut; full text in the package source or upstream/)
```

#### `DBConnection.create_materialized_view_async(self, name: 'str', source: 'Optional[MaterializedViewSource]' = None, *, query: 'Optional[str]' = None, select: 'SelectArg' = None, where: 'Optional[str]' = None, limit: 'Optional[int]' = None, with_no_data: 'bool' = False, exist_ok: 'bool' = False, auto_refresh_enabled: 'Optional[bool]' = None, auto_refresh_interval_seconds: 'Optional[float]' = None, total_cpu_millis: 'Optional[int]' = None, total_memory_bytes: 'Optional[int]' = None, total_gpu_count: 'Optional[int]' = None, gpu_class: 'Optional[str]' = None, gpu_count: 'Optional[int]' = None) -> 'Job[None]'`

```text
Submit materialized-view creation and return its job.

``exist_ok=True`` preserves an existing view without refreshing it.
A skipped creation returns a completed job without a registry job ID.

The job may already be complete in LanceDB Embedded. In LanceDB
Distributed, creation submits CREATE MATERIALIZED VIEW through the SQL
server and the returned ``id`` is the registry job ID. That ID can be
reopened with :meth:`open_job`, and the handle supports registry
progress, events, cancellation, and ``wait`` while the job runs.
Wait for the job before opening or querying the view.

Servers without early registry-handle support return a connection-scoped
query job instead. Its ID cannot be reopened with :meth:`open_job`.
```

#### `DBConnection.create_namespace(self, namespace_path: 'List[str]', mode: 'Optional[str]' = None, properties: 'Optional[Dict[str, str]]' = None) -> 'CreateNamespaceResponse'`

```text
Create a new namespace.

Parameters
----------
namespace_path: List[str]
    The namespace identifier to create.
mode: str, optional
    Creation mode - "create" (fail if exists), "exist_ok" (skip if exists),
    or "overwrite" (replace if exists). Case insensitive.
properties: Dict[str, str], optional
    Properties to set on the namespace.

Returns
-------
CreateNamespaceResponse
    Response containing the properties of the created namespace.
```

#### `DBConnection.create_property_graph(self, name: 'str', nodes: 'Sequence[NodeTable]', edges: 'Sequence[EdgeTable]' = (), *, namespace_path: 'Optional[List[str]]' = None) -> 'PropertyGraph'`

```text
Create a property graph over tables in its namespace.

Each [NodeTable][lancedb.graph.NodeTable] names the table holding one
label's nodes and its key column, and each
[EdgeTable][lancedb.graph.EdgeTable] the table holding one label's
edges and the node keys its source and destination columns reference
-- the shape of SQL/PGQ's ``CREATE PROPERTY GRAPH``. The graph stores
nothing else: a query reads its tables through SQL ``GRAPH_TABLE``, as
they are when it runs.

The database checks the definition against the tables now, so one they
cannot satisfy is refused here rather than at the first query. A name
another property graph holds is an error. Local connections raise
``NotImplementedError``.

>>> import lancedb
>>> from lancedb.graph import EdgeTable, Endpoint, NodeTable
>>> db = lancedb.connect("db://my_database")  # doctest: +SKIP
>>> graph = db.create_property_graph(
...     "social",
...     nodes=[NodeTable("person", key="person_id", label="Person")],
...     edges=[
...         EdgeTable(
...             "knows",
...             label="KNOWS",
...             source=Endpoint("src_id", references=("person", "person_id")),
...             destination=Endpoint(
...                 "dst_id", references=("person", "person_id")
...             ),
...         )
...     ],
... )  # doctest: +SKIP
>>> graph.describe().nodes[0].properties  # doctest: +SKIP
['person_id', 'name']
```

#### `DBConnection.create_secret(self, name: 'str', value: 'str', *, exist_ok: 'bool' = False, namespace_path: 'Optional[List[str]]' = None) -> 'None'`

```text
Create a named Secret in this database.

Fails if the name is taken unless ``exist_ok=True``, which leaves the
existing value unchanged. Use :meth:`alter_secret` to rotate a Secret.
Nothing reads the value back: it is bound to a Function by
name and resolved by the service when that Function runs. Local
connections raise ``NotImplementedError``.

Examples
--------
>>> db.create_secret("api-key", "credential", exist_ok=True)  # doctest: +SKIP
```

#### `DBConnection.create_storage_integration(self, name: 'str', storage_prefix: 'str', *, aws_role_arn: 'Optional[str]' = None, aws_access_key_id_secret: 'Optional[Union[str, SecretReference]]' = None, aws_secret_access_key_secret: 'Optional[Union[str, SecretReference]]' = None, aws_region: 'Optional[str]' = None, storage_provider: "Literal['S3', 'AZURE', 'GCP', 'HUGGINGFACE']" = 'S3', azure_storage_account: 'Optional[str]' = None, azure_tenant_id_secret: 'Optional[Union[str, SecretReference]]' = None, azure_client_id_secret: 'Optional[Union[str, SecretReference]]' = None, azure_client_secret_secret: 'Optional[Union[str, SecretReference]]' = None, azure_storage_account_access_key_secret: 'Optional[Union[str, SecretReference]]' = None, gcp_credentials_json_secret: 'Optional[Union[str, SecretReference]]' = None, huggingface_token_secret: 'Optional[Union[str, SecretReference]]' = None, exist_ok: 'bool' = False, namespace_path: 'Optional[List[str]]' = None) -> 'StorageIntegrationInfo'`

```text
Register storage access, preserving existing configuration with
``exist_ok=True``. Existing names are errors by default.
```

#### `DBConnection.create_table(self, name: 'str', data: 'Optional[DATA]' = None, schema: 'Optional[Union[pa.Schema, LanceModel]]' = None, mode: 'str' = 'create', exist_ok: 'bool' = False, on_bad_vectors: 'str' = 'error', fill_value: 'float' = 0.0, embedding_functions: 'Optional[List[EmbeddingFunctionConfig]]' = None, *, namespace_path: 'Optional[List[str]]' = None, storage_options: 'Optional[Dict[str, str]]' = None, data_storage_version: 'Optional[str]' = None, enable_v2_manifest_paths: 'Optional[bool]' = None, initial_bases: 'Optional[List[Any]]' = None, allow_external_blob_outside_bases: 'bool' = False) -> 'Table'` (name used in intelkb)

```text
Create a [Table][lancedb.table.Table] in the database.

Parameters
----------
name: str
    The name of the table.
namespace_path: List[str], default []
    The namespace to create the table in.
    Empty list represents root namespace.
data: The data to initialize the table, *optional*
    User must provide at least one of `data` or `schema`.
    Acceptable types are:

    - list-of-dict

    - pandas.DataFrame

    - pyarrow.Table or pyarrow.RecordBatch
schema: The schema of the table, *optional*
    Acceptable types are:

    - pyarrow.Schema

    - [LanceModel][lancedb.pydantic.LanceModel]

    Plain binary values are cast into blob columns declared with
    [blob][lancedb.schema.blob]. To construct Arrow record batches
    explicitly, use [blob_array][lancedb.schema.blob_array].
mode: str; default "create"
    The mode to use when creating the table.
    Can be "create", "overwrite", or "exist_ok".
    By default, if the table already exists, an exception is raised.
    If you want to overwrite the table, use mode="overwrite".
    To open an existing table without adding data, use mode="exist_ok".
exist_ok: bool, default False
    If a table by the same name already exists, then raise an exception
    if exist_ok=False. If exist_ok=True, then open the existing table;
    it will not add the provided data but will validate against any
    schema that's specified.
on_bad_vectors: str, default "error"
    How to handle vectors with incorrect sizes, NaNs, or null elements.
... (docstring cut; full text in the package source or upstream/)
```

#### `DBConnection.create_view(self, name: 'str', query: 'str', *, exist_ok: 'bool' = False, namespace_path: 'Optional[List[str]]' = None) -> 'ViewDescription'`

```text
Create a view: a named query the database plans on every read.

The query is planned once, at creation, so one that cannot be planned
is refused now rather than at the first read. A view holds no rows, and
its readers see its sources as they are at read time.

A name already taken is an error unless ``exist_ok=True``, which returns
the existing view's stored query and schema without changing them.
Changing a view is a drop followed by a create. LanceDB Embedded
connections raise ``NotImplementedError``.

>>> import lancedb
>>> db = lancedb.connect("db://my_database")  # doctest: +SKIP
>>> view = db.create_view(
...     "adults", "SELECT name FROM people WHERE age >= 18"
... )  # doctest: +SKIP
>>> view.schema  # doctest: +SKIP
name: string
```

#### `DBConnection.describe_namespace(self, namespace_path: 'List[str]') -> 'DescribeNamespaceResponse'`

```text
Describe a namespace.

Parameters
----------
namespace_path: List[str]
    The namespace identifier to describe.

Returns
-------
DescribeNamespaceResponse
    Response containing the namespace properties.
```

#### `DBConnection.describe_query(self, query_id: 'Union[UUID, str]') -> 'QueryDescription'`

```text
Describe a submitted SQL query by its connection-scoped id.
```

#### `DBConnection.describe_secret(self, name: 'str', *, namespace_path: 'Optional[List[str]]' = None) -> 'SecretInfo'`

```text
What this database records about a Secret: name and timestamps.

Never the value -- there is no code path that could return one. Local
connections raise ``NotImplementedError``.
```

#### `DBConnection.describe_storage_integration(self, name: 'str', *, namespace_path: 'Optional[List[str]]' = None) -> 'StorageIntegrationInfo'`


#### `DBConnection.describe_view(self, name: 'str', *, namespace_path: 'Optional[List[str]]' = None) -> 'ViewDescription'`

```text
What this database records about a view: its defining query and the
schema that query resolved to.

The schema is the one recorded at creation; a source altered since then
shows up when the view is read. LanceDB Embedded connections raise
``NotImplementedError``.
```

#### `DBConnection.drop_all_tables(self, namespace_path: 'Optional[List[str]]' = None)`

```text
Drop all tables from the database

Lists the tables in the selected namespace and drops them one at a time.

Parameters
----------
namespace_path: List[str], optional
    The namespace to drop all tables from.
    None or empty list represents root namespace.
```

#### `DBConnection.drop_database(self)`

```text
Drop database
This is the same thing as dropping all the tables
```

#### `DBConnection.drop_function(self, name: 'str', *, version: 'str', namespace_path: 'Optional[List[str]]' = None) -> 'bool'`

```text
Drop one published Function revision, preserving its siblings.

Returns True when the revision was removed and False for a repeated drop
or a missing name. A revision never published under an existing name is
an error. Dropping the last visible revision releases the name and
schedules physical cleanup in the background. When the remote server
reports dependent warnings, they are emitted as ``UserWarning`` before
this method returns. Use
:meth:`drop_function_async` to
access the query job, whose completion confirms catalog removal of the
revision. Local connections raise NotImplementedError.
```

#### `DBConnection.drop_function_async(self, name: 'str', *, version: 'str', namespace_path: 'Optional[List[str]]' = None) -> 'Tuple[bool, Job]'`

```text
Drop one Function revision and return its SQL query job.

The boolean reports removal of the requested revision from the catalog;
sibling revisions and their grants remain available. The job has type
``query`` and its ID is the SQL query UUID. Repeated waits confirm that
revision's removal. Only the last visible revision's drop releases the
name and schedules background object cleanup. LanceDB Embedded
connections raise NotImplementedError.
```

#### `DBConnection.drop_materialized_view(self, name: 'str', namespace_path: 'Optional[List[str]]' = None) -> 'None'`

```text
Drop a materialized view.

In LanceDB Enterprise, drops wait for the SQL command to remove the
catalog binding.
Physical cleanup continues in the background.
```

#### `DBConnection.drop_materialized_view_async(self, name: 'str', namespace_path: 'Optional[List[str]]' = None) -> 'Job[None]'`

```text
Start dropping a materialized view and return its job.

The job may already be complete in LanceDB Embedded. In LanceDB
Enterprise, jobs have
type ``query`` and use the SQL query ID as ``id``. Waiting confirms
catalog removal; physical cleanup continues in the background.
```

#### `DBConnection.drop_namespace(self, namespace_path: 'List[str]', mode: 'Optional[str]' = None, behavior: 'Optional[str]' = None) -> 'DropNamespaceResponse'`

```text
Drop a namespace.

Parameters
----------
namespace_path: List[str]
    The namespace identifier to drop.
mode: str, optional
    Whether to skip if not exists ("SKIP") or fail ("FAIL"). Case insensitive.
behavior: str, optional
    Whether to restrict drop if not empty ("RESTRICT") or cascade ("CASCADE").
    Case insensitive.

Returns
-------
DropNamespaceResponse
    Response containing properties and transaction_id if applicable.
```

#### `DBConnection.drop_property_graph(self, name: 'str', *, namespace_path: 'Optional[List[str]]' = None) -> 'None'`

```text
Drop a property graph and wait for its definition to be deleted.

The tables it reads are untouched: a property graph holds no rows of
its own. Local connections raise ``NotImplementedError``.
```

#### `DBConnection.drop_secret(self, name: 'str', *, namespace_path: 'Optional[List[str]]' = None) -> 'None'`

```text
Drop a Secret.

Functions bound to it fail at their next job, naming the Secret; that
is the revocation path. The name becomes free to reuse, and a new
Secret under it is picked up by everything still bound to that name.
LanceDB Embedded connections raise ``NotImplementedError``.
```

#### `DBConnection.drop_storage_integration(self, name: 'str', *, namespace_path: 'Optional[List[str]]' = None) -> 'None'`


#### `DBConnection.drop_table(self, name: 'str', namespace_path: 'Optional[List[str]]' = None)`

```text
Drop a table from the database.

Parameters
----------
name: str
    The name of the table.
namespace_path: List[str], default []
    The namespace to drop the table from.
    Empty list represents root namespace.
```

#### `DBConnection.drop_table_async(self, name: 'str', namespace_path: 'Optional[List[str]]' = None) -> 'Job'`

```text
Start dropping a table and return its cleanup job.
```

#### `DBConnection.drop_view(self, name: 'str', *, namespace_path: 'Optional[List[str]]' = None) -> 'None'`

```text
Drop a view and wait for catalog removal.

The tables it reads are untouched: a view holds no rows of its own. Use
:meth:`drop_view_async` to retain its SQL query job. Completion confirms
catalog removal; physical cleanup continues in the background.
LanceDB Embedded connections raise ``NotImplementedError``.
```

#### `DBConnection.drop_view_async(self, name: 'str', *, namespace_path: 'Optional[List[str]]' = None) -> "'Job[None]'"`

```text
Drop a view and return its SQL query job.

The job has type ``query`` and its ID is the SQL query UUID. Call
:meth:`Job.wait` to confirm catalog removal. Physical cleanup continues
in the background. Local connections raise ``NotImplementedError``.
```

#### `DBConnection.execute_query(self, query: 'str', *, default_namespace_path: 'Optional[List[str]]' = None, parameters: 'Optional[QueryParameters]' = None, timeout: 'Optional[timedelta]' = None, read_timeout: 'Optional[timedelta]' = None, cancel_on_drop: 'bool' = False) -> 'pa.RecordBatchReader'`

```text
Execute SQL and return a blocking Arrow reader.

This submits through :meth:`execute_query_async` and waits until the
initial result stream is readable. It does not wait for the full query
to finish. A statement that ran as a server-side SQL job exposes the
durable Job Registry id in the reader schema metadata under
``x-lancedb-sql-job-id``. Use :meth:`execute_query_async` when the
query handle itself is needed.
```

#### `DBConnection.execute_query_async(self, query: 'str', *, default_namespace_path: 'Optional[List[str]]' = None, parameters: 'Optional[QueryParameters]' = None, timeout: 'Optional[timedelta]' = None, read_timeout: 'Optional[timedelta]' = None, cancel_on_drop: 'bool' = False) -> 'SqlQuery'`

```text
Start executing SQL and return its query handle.

``parameters`` binds values to the statement's ``$1`` / ``$name``
placeholders. They travel as Arrow rather than as SQL text, so a
float keeps its exact value and type and a vector stays a compact
fixed-size list. A list binds by position, a dict binds by name, and
a one-row ``pyarrow.RecordBatch`` or ``pyarrow.Table`` binds both
ways. A 1-D numpy or pyarrow array becomes a fixed-size list of its
element type, the shape of a vector column:

.. code-block:: python

    db.execute_query(
        "SELECT id FROM docs ORDER BY distance(vector, $1) LIMIT $2",
        parameters=[np.array([0.1, 0.2, 0.3], dtype=np.float32), 10],
    )

Parameters are supported in queries and, on compatible Enterprise servers,
scalar filter values in ``PREWARM`` and ``EXPLAIN PREWARM``. Support for
other statement types depends on the server.

With or without parameters, the server chooses whether to stream rows on the
initial call or return a polling continuation. The reader follows
either path transparently. Dropping an unread handle or its reader
stops a directly streamed query. Set ``cancel_on_drop=True`` to also
attempt cancellation of deferred Flight execution when its unread handle
or reader is dropped. By default, deferred queries can be detached.
Open ``reader()`` directly: a streamed query needs its reader to make
progress and reports ``running`` until the stream ends.
Once a server-side SQL job exists, ``describe().job_id`` exposes its
dur
... (docstring cut; full text in the package source or upstream/)
```

#### `DBConnection.get_function(self, name: 'str', *, version: 'Optional[Union[int, str]]' = None, namespace_path: 'Optional[List[str]]' = None) -> 'FunctionVersion'`

```text
Open an immutable Function version from the remote catalog.

``version`` may be an integer or string. When omitted, the server
resolves the latest currently visible revision and returns that exact
immutable version.
```

#### `DBConnection.is_open(self) -> 'bool'`

```text
Return True if the connection is open.
```

#### `DBConnection.list_functions(self, *, namespace_path: 'Optional[List[str]]' = None, page_token: 'Optional[str]' = None, page_limit: 'Optional[int]' = None) -> 'Listing[FunctionVersion]'`

```text
List every published immutable Function version in a namespace.

Functions in child namespaces are not included. Results are ordered by
Function name then numeric version. Remote connections use
``SHOW FUNCTIONS HISTORY`` to include every revision.
LanceDB Embedded connections raise
``NotImplementedError``.

Examples
--------
List the identities available to use in Function-backed columns:

'''python
[(function.name, function.version) for function in db.list_functions()]
'''

Returns a lazy iterator. ``page_limit`` limits each request, not the total;
``page_token`` resumes from a saved token. Requests and errors occur during
iteration. See [pagination state][lancedb.listing.AsyncListing].
```

#### `DBConnection.list_gpu_classes(self) -> 'List[GpuClass]'`

```text
List the operator-configured Function GPU classes.

Each record names the class and reports its configured GPU model,
memory, per-worker GPU limit, and CPU, memory, and ephemeral-storage
limits. This describes configured hardware, not current free capacity.

LanceDB Enterprise only; the principal needs System Usage permission.
Raises ``NotImplementedError`` when the server predates
``GET /v1/gpu/classes``.
```

#### `DBConnection.list_jobs(self, *, page_token: 'Optional[str]' = None, page_limit: 'Optional[int]' = None, table: 'Optional[str]' = None, namespace_path: 'Optional[List[str]]' = None, state: "Optional[Literal['in_progress', 'succeeded', 'failed', 'canceled', 'timed_out']]" = None, job_type: 'Optional[str]' = None, job_types: 'Optional[List[str]]' = None, created_at_gte_millis: 'Optional[int]' = None, created_at_lt_millis: 'Optional[int]' = None) -> 'Listing[JobInfo]'`

```text
List server-side jobs, optionally filtered before pagination.

``table`` names a table in ``namespace_path`` (the root by default).
Listings include all branches of the table. A namespace filter requires
``table``.
``state`` uses registry states such as ``in_progress``, ``succeeded``,
``failed``, ``timed_out``, and ``canceled``, rather than the SDK's
``running``/``finished`` labels. Set either ``job_type`` or ``job_types``.
Creation-time bounds are Unix milliseconds, inclusive at
``created_at_gte_millis`` and exclusive at ``created_at_lt_millis``.

Returns a lazy iterator. ``page_limit`` limits each request, not the total.
Resume a ``page_token`` with the same filters. Requests and errors occur
during iteration. See [pagination state][lancedb.listing.AsyncListing].

For example, to inspect up to five jobs without fetching all history::

    jobs = db.list_jobs(table="events", page_limit=5)
    first_five = jobs[:5]
```

#### `DBConnection.list_materialized_views(self, *, page_token: 'Optional[str]' = None, page_limit: 'Optional[int]' = None) -> 'Listing[str]'`

```text
The names of the materialized views in this database.

Local listings inspect table schemas one page at a time.

Returns a lazy iterator. ``page_limit`` limits each request, not the total;
``page_token`` resumes from a saved token. Requests and errors occur during
iteration. See [pagination state][lancedb.listing.AsyncListing].
```

#### `DBConnection.list_namespaces(self, namespace_path: 'Optional[List[str]]' = None, page_token: 'Optional[str]' = None, limit: 'Optional[int]' = None) -> 'NamespaceListing'`

```text
List immediate child namespace names in the given namespace.

Parameters
----------
namespace_path: List[str], default []
    The parent namespace to list namespaces in.
    Empty list represents root namespace.
page_token: str, optional
    Token for pagination. Use the token from a previous response
    to get the next page of results.
limit: int, optional
    The maximum number of results to return.

Returns
-------
NamespaceListing
    Response containing namespace names and optional page_token for pagination.
```

#### `DBConnection.list_property_graphs(self, *, namespace_path: 'Optional[List[str]]' = None, page_token: 'Optional[str]' = None, page_limit: 'Optional[int]' = None) -> 'Listing[str]'`

```text
The names of the property graphs in one namespace.

Names only; a definition comes from
[PropertyGraph.describe][lancedb.graph.PropertyGraph.describe]. Local
connections raise ``NotImplementedError``.

Returns a lazy iterator. ``page_limit`` limits each request, not the total;
``page_token`` resumes from a saved token. Requests and errors occur during
iteration. See [pagination state][lancedb.listing.AsyncListing].
```

#### `DBConnection.list_secrets(self, *, namespace_path: 'Optional[List[str]]' = None, page_token: 'Optional[str]' = None, page_limit: 'Optional[int]' = None) -> 'Listing[str]'`

```text
The names of every Secret in this database.

Names only. No method returns a stored credential, by construction
rather than by policy. LanceDB Embedded connections raise
``NotImplementedError``.

Returns a lazy iterator. ``page_limit`` limits each request, not the total;
``page_token`` resumes from a saved token. Requests and errors occur during
iteration. See [pagination state][lancedb.listing.AsyncListing].
```

#### `DBConnection.list_storage_integrations(self, *, namespace_path: 'Optional[List[str]]' = None, page_token: 'Optional[str]' = None, page_limit: 'Optional[int]' = None) -> 'Listing[str]'`


#### `DBConnection.list_tables(self, namespace_path: 'Optional[List[str]]' = None, page_token: 'Optional[str]' = None, limit: 'Optional[int]' = None) -> 'TableListing'`

```text
Iterate over all tables in this database, fetching pages as needed.

``list_tables().tables`` contains only the first page (100 names by
default). Use ``list(list_tables())`` to collect all names, or
``table_exists([name])`` to check whether a particular table exists.

Parameters
----------
namespace_path: List[str], optional
    The namespace to list tables in.
    None or empty list represents root namespace.
page_token: str, optional
    Token for pagination. Use the token from a previous response
    to get the next page of results.
limit: int, optional
    The maximum number of results to return, default 100.
    Zero returns an empty page without a continuation token.

Returns
-------
TableListing
    Response containing table names and optional page_token for pagination.
```

#### `DBConnection.list_views(self, *, namespace_path: 'Optional[List[str]]' = None, page_token: 'Optional[str]' = None, page_limit: 'Optional[int]' = None) -> 'Listing[str]'`

```text
The names of the views in one namespace.

Names only; a definition comes from
[describe_view][lancedb.db.DBConnection.describe_view]. Local
connections raise ``NotImplementedError``.

Returns a lazy iterator. ``page_limit`` limits each request, not the total;
``page_token`` resumes from a saved token. Requests and errors occur during
iteration. See [pagination state][lancedb.listing.AsyncListing].
```

#### `DBConnection.namespace_client(self) -> 'LanceNamespace'`

```text
Get the equivalent namespace client for this connection.

For native storage connections, this returns a DirectoryNamespace
pointing to the same root with the same storage options.

For namespace connections, this returns the backing namespace client.

For LanceDB Enterprise connections, this returns a RestNamespace
with the same URI and authentication headers.

Returns
-------
LanceNamespace
    The namespace client for this connection.
```

#### `DBConnection.namespace_exists(self, namespace_id: 'List[str]') -> 'bool'`

```text
Check if a namespace exists.

Parameters
----------
namespace_id: List[str]
    The namespace identifier to check.

Returns
-------
bool
    True if the namespace exists, False otherwise.

Raises
------
NotImplementedError
    If the connection type does not support namespace operations.
```

#### `DBConnection.open_job(self, job_id: 'str') -> 'Job'`

```text
Open a server-side job by id, returning a handle with its record
already populated.

The returned [Job][lancedb.job.Job] answers for its own state,
specification, result, failure and event history, so there is no
separate connection-level call for any of them.

For a column refresh, ``wait()`` returns a
[RefreshColumnResult][lancedb.functions.RefreshColumnResult], including
when the refresh was started through SQL. Other job types return
``None`` from ``wait()``; their persisted result is available through
``job.result()`` after ``job.checkout_latest()``.

Raises `JobNotFoundError` when the server has no such job, the way
`open_table` does for a missing table.
```

#### `DBConnection.open_materialized_view(self, name: 'str') -> 'MaterializedView'`

```text
Open the materialized view named ``name``.

Raises ``ValueError`` if the table exists but is not a materialized
view.
```

#### `DBConnection.open_property_graph(self, name: 'str', *, namespace_path: 'Optional[List[str]]' = None) -> 'PropertyGraph'`

```text
Open the property graph named ``name``.

The graph is described to check that it exists, so a name no property
graph holds raises [HttpError][lancedb.remote.errors.HttpError] with
``status_code`` 404. Local connections raise ``NotImplementedError``.
```

#### `DBConnection.open_table(self, name: 'str', *, namespace_path: 'Optional[List[str]]' = None, storage_options: 'Optional[Dict[str, str]]' = None, index_cache_size: 'Optional[int]' = None, branch: 'Optional[str]' = None, version: 'Optional[int]' = None) -> 'Table'` (name used in intelkb)

```text
Open a Lance Table in the database.

Parameters
----------
name: str
    The name of the table.
namespace_path: List[str], optional
    The namespace to open the table from.
    None or empty list represents root namespace.
index_cache_size: int, default 256
    **Deprecated**: Use session-level cache configuration instead.
    Create a Session with custom cache sizes and pass it to lancedb.connect().

    Set the size of the index cache, specified as a number of entries

    The exact meaning of an "entry" will depend on the type of index:
    * IVF - there is one entry for each IVF partition
    * BTREE - there is one entry for the entire index

    This cache applies to the entire opened table, across all indices.
    Setting this value higher will increase performance on larger datasets
    at the expense of more RAM
storage_options: dict, optional
    Additional options for the storage backend. Options already set on the
    connection will be inherited by the table, but can be overridden here.
    See available options at
    <https://docs.lancedb.com/storage/>
branch: str, optional
    If provided, open a handle scoped to this branch instead of the
    default branch. Reads and writes operate in the branch's context.
version: int, optional
    If provided, open the table pinned to this version, producing a
    read-only handle. Composes with ``branch``: when both are given,
    opens that branch at the version; otherwise opens ``main`` at the
    version. Call ``checko
... (docstring cut; full text in the package source or upstream/)
```

#### `DBConnection.pause_job(self, job_id: 'str') -> 'str'`

```text
Pause a server-side job by id.

The job's workers drain and it stays parked until resumed. Returns
"pausing", "already_paused", or "committing" -- a job finalizing its
results cannot be parked; retry shortly.
```

#### `DBConnection.rename_table(self, cur_name: 'str', new_name: 'str', cur_namespace_path: 'Optional[List[str]]' = None, new_namespace_path: 'Optional[List[str]]' = None)`

```text
Rename a table in the database.

Parameters
----------
cur_name: str
    The current name of the table.
new_name: str
    The new name of the table.
cur_namespace_path: List[str], optional
    The namespace of the current table.
    None or empty list represents root namespace.
new_namespace_path: List[str], optional
    The namespace to move the table to.
    If not specified, defaults to the same as cur_namespace.
```

#### `DBConnection.resume_job(self, job_id: 'str') -> 'str'`

```text
Resume a paused server-side job by id.

Its workers pick their work back up from checkpoints. Returns
"resumed", "still_pausing" -- the pause's worker drain is not
confirmed yet; retry shortly -- or "not_paused".
```

#### `DBConnection.serialize(self) -> 'str'` (name used in intelkb)

```text
Serialize this connection for reconstruction.

The returned string can be passed to :func:`lancedb.deserialize_conn`
to recreate an equivalent connection, e.g. in a remote worker.

Returns
-------
str
    Serialized representation of this connection.
```

#### `DBConnection.server_info(self) -> 'ServerInfo'`

```text
Return the responding server's build and Function runtime information.

This call submits no query, Function, or job. The response is a
JSON-compatible dictionary, convenient to include in a bug report::

    info = db.server_info()
    print(info["query_node"])  # release, git_sha, build_date

Requires System Usage permission. Embedded connections and older
servers without this endpoint raise ``NotImplementedError``.
Different calls can reach different builds during a rolling upgrade.
Configured images do not identify the version of a running job.
```

#### `DBConnection.table_exists(self, table_id: 'List[str]') -> 'bool'` (name used in intelkb)

```text
Check if a table exists.

Use this method instead of checking membership in
``list_tables().tables``, which contains only one page of table names.

Parameters
----------
table_id: List[str]
    The table identifier to check (full path including namespace
    segments and table name).

Returns
-------
bool
    True if the table exists, False if it is not found.
    Other errors, including permission errors, are propagated.

Raises
------
NotImplementedError
    If the connection type does not support table existence checks.

Examples
--------
>>> def check_table(conn):
...     root_exists = conn.table_exists(["events"])
...     nested_exists = conn.table_exists(["analytics", "events"])
...     return root_exists, nested_exists
```

#### `DBConnection.table_names(self, page_token: 'Optional[str]' = None, limit: 'Optional[int]' = None, *, namespace_path: 'Optional[List[str]]' = None) -> 'Iterable[str]'` (name used in intelkb)

```text
List all tables in this database, in sorted order

Parameters
----------
namespace_path: List[str], default []
    The namespace to list tables in.
    Empty list represents root namespace.
page_token: str, optional
    The token to use for pagination. If not present, start from the beginning.
    Typically, this token is last table name from the previous page.
limit: int, optional
    The maximum number of tables to return. None returns all tables;
    zero returns an empty list.

Returns
-------
Iterable of str
```
- `uri` property: The URI of this database.

### `lancedb.listing.NamespaceListing` (class)

Source: `lancedb/listing.py:321`.

Signature: `NamespaceListing(inner: '_AsyncPagedNameListing')`

```text
Namespace iterator retaining the current page as a list.

For example::

    page = db.list_namespaces(limit=20)
    print(page.namespaces, page.page_token)
```

Public members:


#### `NamespaceListing.__init__(self, inner: '_AsyncPagedNameListing')` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```
- `namespaces` property

#### `NamespaceListing.num_page_results(self) -> 'int'`

- `page_token` property

### `lancedb.listing.TableListing` (class)

Source: `lancedb/listing.py:300`.

Signature: `TableListing(inner: '_AsyncPagedNameListing')`

```text
Table iterator retaining the current page as a list.

Iteration fetches all pages. The ``tables`` attribute contains only the
current page, so use ``db.table_exists([name])`` or ``name in db`` for
existence checks. Use ``list(db.list_tables())`` to collect all names.

For example::

    page = db.list_tables(limit=20)
    print(page.tables, page.page_token)
    for name in db.list_tables(limit=20):
        print(name)
```

Public members:


#### `TableListing.__init__(self, inner: '_AsyncPagedNameListing')` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `TableListing.num_page_results(self) -> 'int'`

- `page_token` property
- `tables` property (name used in intelkb): A copy of the table names in the most recently fetched page.

### `lancedb.storage_integration.StorageIntegrationInfo` (class)

Source: `lancedb/storage_integration.py:19`.

Signature: `StorageIntegrationInfo(name: str, database: str, namespace_path: list[str], storage_provider: Literal['S3', 'AZURE', 'GCP', 'HUGGINGFACE'], storage_prefix: str, aws_region: Optional[str], aws_account_id: str, aws_iam_principal_arn: str, aws_external_id: str, created_at_millis: int, access_verified: bool, trust_policy: Optional[Dict[str, Any]], permissions_policy: Optional[Dict[str, Any]], configuration_instructions: str, aws_role_arn: Optional[str] = None, aws_access_key_id_secret: Optional[lancedb.storage_integration.SecretReference] = None, aws_secret_access_key_secret: Optional[lancedb.storage_integration.SecretReference] = None, azure_storage_account: Optional[str] = None, azure_tenant_id_secret: Optional[lancedb.storage_integration.SecretReference] = None, azure_client_id_secret: Optional[lancedb.storage_integration.SecretReference] = None, azure_client_secret_secret: Optional[lancedb.storage_integration.SecretReference] = None, gcp_credentials_json_secret: Optional[lancedb.storage_integration.SecretReference] = None, huggingface_token_secret: Optional[lancedb.storage_integration.SecretReference] = None, azure_storage_account_access_key_secret: Optional[lancedb.storage_integration.SecretReference] = None) -> None`

```text
Registered cloud configuration and setup instructions.

``configuration_instructions`` is a single sentence of setup guidance for
display; its wording may change. Use the structured identity and policy fields
instead of parsing that text. Creating this object does not verify AWS access
or configure a storage operation to use it. Static-key authentication stores
only Secret references. No field contains AWS credentials.
```

Public members:


#### `StorageIntegrationInfo.__init__(self, name: str, database: str, namespace_path: list[str], storage_provider: Literal['S3', 'AZURE', 'GCP', 'HUGGINGFACE'], storage_prefix: str, aws_region: Optional[str], aws_account_id: str, aws_iam_principal_arn: str, aws_external_id: str, created_at_millis: int, access_verified: bool, trust_policy: Optional[Dict[str, Any]], permissions_policy: Optional[Dict[str, Any]], configuration_instructions: str, aws_role_arn: Optional[str] = None, aws_access_key_id_secret: Optional[lancedb.storage_integration.SecretReference] = None, aws_secret_access_key_secret: Optional[lancedb.storage_integration.SecretReference] = None, azure_storage_account: Optional[str] = None, azure_tenant_id_secret: Optional[lancedb.storage_integration.SecretReference] = None, azure_client_id_secret: Optional[lancedb.storage_integration.SecretReference] = None, azure_client_secret_secret: Optional[lancedb.storage_integration.SecretReference] = None, gcp_credentials_json_secret: Optional[lancedb.storage_integration.SecretReference] = None, huggingface_token_secret: Optional[lancedb.storage_integration.SecretReference] = None, azure_storage_account_access_key_secret: Optional[lancedb.storage_integration.SecretReference] = None) -> None` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```
- `aws_access_key_id_secret` = NoneType
- `aws_role_arn` = NoneType
- `aws_secret_access_key_secret` = NoneType
- `azure_client_id_secret` = NoneType
- `azure_client_secret_secret` = NoneType
- `azure_storage_account` = NoneType
- `azure_storage_account_access_key_secret` = NoneType
- `azure_tenant_id_secret` = NoneType
- `gcp_credentials_json_secret` = NoneType
- `huggingface_token_secret` = NoneType

### `lancedb.listing.Listing` (class)

Source: `lancedb/listing.py:65`.

Signature: `Listing(inner: 'AsyncListing[T]')`

```text
A lazy synchronous iterator with inspectable pagination state.

For example::

    for name in connection.list_views(page_limit=20):
        print(name)

Use ``list(connection.list_views())`` to collect all results.

Indexes and slices refer to the remaining items and do not consume them.
A bounded forward slice, such as ``listing[:5]``, fetches only enough pages
to reach its stop. ``len(listing)``, negative indexes, and open-ended or
reverse slices fetch and cache all remaining results. Iteration then drains
that cache. These operations may perform requests and raise request errors.
```

Public members:


#### `Listing.__init__(self, inner: 'AsyncListing[T]')` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `Listing.num_page_results(self) -> 'int'`

```text
Return the number of cached items available without another request.
```

#### `Listing.page_token(self) -> 'Optional[str]'`

```text
Return the next request's token.

See [AsyncListing.page_token][lancedb.listing.AsyncListing.page_token]
for initial, cached, final-page, and error behavior.
Indexing, slicing, and counting can also advance this token; drain all
``num_page_results()`` cached items before resuming from it.
```

### `lancedb.table.Table` (class)

Source: `lancedb/table.py:1493`.

Signature: `Table()`

```text
A Table is a collection of Records in a LanceDB Database.

Examples
--------

Create using [DBConnection.create_table][lancedb.DBConnection.create_table]
(more examples in that method's documentation).

>>> import lancedb
>>> db = lancedb.connect("./.lancedb")
>>> table = db.create_table("my_table", data=[{"vector": [1.1, 1.2], "b": 2}])
>>> table.head()
pyarrow.Table
vector: fixed_size_list<item: float>[2]
  child 0, item: float
b: int64
----
vector: [[[1.1,1.2]]]
b: [[2]]

Can append new data with [Table.add()][lancedb.table.Table.add].

>>> table.add([{"vector": [0.5, 1.3], "b": 4}])
AddResult(version=2)

Can query the table with [Table.search][lancedb.table.Table.search].

>>> table.search([0.4, 0.4]).select(["b", "vector"]).to_pandas()
   b      vector  _distance
0  4  [0.5, 1.3]       0.82
1  2  [1.1, 1.2]       1.13

Search queries are much faster when an index is created. See
[Table.create_index][lancedb.table.Table.create_index].
```

Public members:


#### `Table.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `Table.add(self, data: 'DATA', mode: 'AddMode' = 'append', on_bad_vectors: 'OnBadVectorsType' = 'error', fill_value: 'float' = 0.0, progress: 'Optional[Union[bool, Callable, Any]]' = None, write_parallelism: 'Optional[int]' = None, allow_external_blob_outside_bases: 'bool' = False, retries: 'Optional[int]' = None) -> 'AddResult'` (name used in intelkb)

```text
Add more data to the [Table][lancedb.table.Table].

Plain binary values are cast into blob columns using the table's schema.
To construct Arrow record batches explicitly, use
[blob_array][lancedb.schema.blob_array].

Parameters
----------
data: DATA
    The data to insert into the table. Acceptable types are:

    - list-of-dict

    - pandas.DataFrame

    - pyarrow.Table or pyarrow.RecordBatch
mode: str
    The mode to use when writing the data. Valid values are
    "append" and "overwrite". Overwrite adopts explicitly declared blob
    layouts, while inferred bytes retain the existing blob v2 fields.
on_bad_vectors: str, default "error"
    How to handle vectors with incorrect sizes, NaNs, or null elements.
    One of "error", "drop", "fill", "null".
fill_value: float, default 0.
    The value to use when filling vectors. Only used if on_bad_vectors="fill".
progress: bool, callable, or tqdm-like, optional
    Progress reporting during the add operation. Can be:

    - ``True`` to automatically create and display a tqdm progress
      bar (requires ``tqdm`` to be installed)::

        table.add(data, progress=True)

    - A **callable** that receives a dict with keys ``output_rows``,
      ``output_bytes``, ``total_rows``, ``elapsed_seconds``,
      ``active_tasks``, ``total_tasks``, and ``done``::

        def on_progress(p):
            print(f"{p['output_rows']}/{p['total_rows']} rows, "
                  f"{p['active_tasks']}/{p['total_tasks']} workers")
        table.a
... (docstring cut; full text in the package source or upstream/)
```

#### `Table.add_columns(self, transforms: 'Mapping[str, str | FunctionApplication] | FunctionApplication | pa.Field | List[pa.Field] | pa.Schema | DATA | pa.RecordBatch | pa.RecordBatchReader | pl.DataFrame | None' = None, *, computed: 'Dict[str, str] | None' = None, auto_refresh_enabled: 'bool | None' = None, auto_refresh_interval_seconds: 'int | None' = None, total_cpu_millis: 'Optional[int]' = None, total_memory_bytes: 'Optional[int]' = None, total_gpu_count: 'Optional[int]' = None, gpu_class: 'Optional[str]' = None, gpu_count: 'Optional[int]' = None)`

```text
Add new columns with defined values.

Parameters
----------
transforms: Mapping[str, str | FunctionApplication], FunctionApplication,
    pa.Field, List[pa.Field], pa.Schema, pandas.DataFrame,
    polars.DataFrame, pa.Table, pa.RecordBatch, pa.RecordBatchReader
    A map of column name to a SQL expression to use to calculate the
    value of the new column. These expressions will be evaluated for
    each row in the table, and can reference existing columns.
    Alternatively, a pyarrow Field or Schema can be provided to add
    new columns with the specified data types. The new columns will
    be initialized with null values.

    A mapping of column names to ``FunctionApplication`` values declares
    all bindings in one schema commit. Each column holds its scalar
    or entire named-struct result. A bare named-struct application expands
    its ordered result fields as one atomic binding. Set field aliases
    with ``rename(columns=...)``.
    Function columns are supported only in LanceDB
    Enterprise.

    On local tables, a pandas or Polars DataFrame, PyArrow Table,
    RecordBatch, or RecordBatchReader supplies precomputed new-column
    values. Supply exactly one row per current live table row, in storage
    scan order; pandas indexes are ignored. The input contains only new
    columns. Readers are consumed once, and their batch boundaries need
    not match table fragments. Keep the table unchanged between computing
    these values and calling add_columns. Data
... (docstring cut; full text in the package source or upstream/)
```

#### `Table.alter_columns(self, *alterations: 'Iterable[Dict[str, str]]')`

```text
Alter column names and nullability.

Parameters
----------
alterations : Iterable[Dict[str, Any]]
    A sequence of dictionaries, each with the following keys:
    - "path": str
        The column path to alter. For a top-level column, this is the name.
        For a nested column, this is the dot-separated path, e.g. "a.b.c".
    - "rename": str, optional
        The new name of the column. If not specified, the column name is
        not changed.
    - "data_type": pyarrow.DataType, optional
       The new data type of the column. Existing values will be casted
       to this type. If not specified, the column data type is not changed.
    - "nullable": bool, optional
        Whether the column should be nullable. If not specified, the column
        nullability is not changed. Only non-nullable columns can be changed
        to nullable. Currently, you cannot change a nullable column to
        non-nullable.

    Each alteration must specify at least one of "rename", "data_type",
    or "nullable". The legacy key "name" is also accepted for renaming.
    Unknown keys raise ValueError before any alterations are applied.

    Local tables reject renaming source or vector columns used by an
    embedding function with ValueError, preserving the embedding binding.

Returns
-------
AlterColumnsResult
    version: the new version number of the table after the alteration.
```

#### `Table.blob_columns(self) -> 'list[str]'`

```text
Names of blob v1 and v2 columns that can be fetched by row id.

Struct-nested blobs use dotted paths. Blobs inside lists are omitted
because a row id does not identify an individual list element.
```
- `branches` property (name used in intelkb): Branch management for the table.

#### `Table.checkout(self, version: 'Union[int, str]')`

```text
Checks out a specific version of the Table

Any read operation on the table will now access the data at the checked out
version. As a consequence, calling this method will disable any read consistency
interval that was previously set.

This is a read-only operation that turns the table into a sort of "view"
or "detached head".  Other table instances will not be affected.  To make the
change permanent you can use the `[Self::restore]` method.

Any operation that modifies the table will fail while the table is in a checked
out state. To return the table to a normal state use
`[Self::checkout_latest]`.

For Enterprise tables, a tag must belong to this handle's current branch.
To read a tag on another branch, first obtain that branch's handle with
`table.branches.checkout("branch_name")`, then call `checkout(tag)` on
that handle. A tag on another branch raises an error without changing
the current selection.

Parameters
----------
version: int | str,
    The version to check out. A version number (`int`) or a tag
    (`str`) can be provided.
```

#### `Table.checkout_latest(self)`

```text
Ensures the table is pointing at the latest version

This can be used to manually update a table when the read_consistency_interval
is None
It can also be used to undo a `[Self::checkout]` operation
```

#### `Table.cleanup_async(self, *, min_age_seconds: 'Optional[int]' = None) -> 'Job[CleanupResult]'`

```text
Submit durable remote version cleanup through SQL VACUUM.

Omitted retention inherits selected table/branch then deployment policy.
Requires Ownership and parent Usage. Local/historical handles are unsupported.
Disable/drain automatic cleanup and prevent other cleanup, tag/branch
publication and restore until completion, including direct storage clients.
The server does not enforce coordination. Cancellation cannot undo deletion
or prove storage I/O stopped. Preview is available without deletion.

Save ``job.id()`` to reopen with ``db.open_job(id)``. Waiting returns
[CleanupResult][lancedb.cleanup.CleanupResult]; timeout leaves work running.
Unknown totals after retry/recovery remain None. Auxiliary sweeps are
best effort and excluded from the version-deletion counts.

>>> job = table.cleanup_async(min_age_seconds=604800)  # doctest: +SKIP
>>> result = job.wait()  # doctest: +SKIP
```

#### `Table.cleanup_old_versions(self, older_than: 'Optional[timedelta]' = None, *, delete_unverified: 'bool' = False) -> "'CleanupStats'"`

```text
Clean up old versions of the table, freeing disk space.

Parameters
----------
older_than: timedelta, default None
    The minimum age of the version to delete. If None, then this defaults
    to two weeks.
delete_unverified: bool, default False
    Because they may be part of an in-progress transaction, files newer
    than 7 days old are not deleted by default. If you are sure that
    there are no in-progress transactions, then you can set this to True
    to delete all files older than `older_than`.

Returns
-------
CleanupStats
    The stats of the cleanup operation, including how many bytes were
    freed.

See Also
--------
[Table.optimize][lancedb.table.Table.optimize]: A more comprehensive
    optimization operation that includes cleanup as well as other operations.

Notes
-----
This function is not available in LanceDB Enterprise, which manages
cleanup for you automatically.
```

#### `Table.column_status(self, column: 'str') -> 'FunctionColumnStatus'`

```text
Return exact status for one Function-backed output column.
```

#### `Table.column_statuses(self, column: 'Optional[str]' = None) -> 'list[FunctionColumnStatus]'`

```text
Return exact status for Function-backed output columns.

All statuses describe one server table version. ``column=None`` returns
every Function output. This operation is available on LanceDB
Enterprise tables. A table handle pinned to an exact version requests
that version; a latest handle retains the normal read-freshness
behavior.
```

#### `Table.compact_async(self, *, compaction_options: 'Optional[CompactionOptions]' = None) -> 'Job[CompactionResult]'`

```text
Submit remote compaction and return a durable job after acceptance.

Uses SQL OPTIMIZE with the table handle's branch and namespace. Supports
the four per-job settings in
[CompactionOptions][lancedb.table.CompactionOptions].
Requires a compatible remote server, table Ownership and parent Usage.
Local and historical-version handles are unsupported. Existing
``optimize()`` retains its return-on-submission behavior remotely.

``job.wait()`` waits for the actual rewrite and returns
[CompactionResult][lancedb.compaction.CompactionResult]. Partial/bounded
runs report uncommitted rows and ``more_work``; unknown file statistics
are None. Servers without a result payload raise an error rather than
returning fabricated zero statistics. Wait timeouts do not cancel work.
Save ``job.id()`` and reopen with ``db.open_job(id)``. Monitoring and
cancellation use generic HTTP job APIs and their existing permissions.

>>> job = table.compact_async(  # doctest: +SKIP
...     compaction_options={"target_rows_per_fragment": 1000})
>>> result = job.wait()  # doctest: +SKIP
>>> print(result.rows_succeeded)  # doctest: +SKIP
```

#### `Table.compact_files(self, *args, **kwargs)`

```text
Run the compaction process on the table.
This can be run after making several small appends to optimize the table
for faster reads.

Arguments are passed onto Lance's
`lance.dataset.DatasetOptimizer.compact_files`.
For most cases, the default should be fine.

See Also
--------
[Table.optimize][lancedb.table.Table.optimize]: A more comprehensive
    optimization operation that includes cleanup as well as other operations.

Notes
-----
This function is not available in LanceDB Enterprise, which manages
compaction for you automatically.
```

#### `Table.count_rows(self, filter: 'Optional[str]' = None) -> 'int'` (name used in intelkb)

```text
Count the number of rows in the table.

Parameters
----------
filter: str, optional
    A SQL where clause to filter the rows to count.
```

#### `Table.create_fts_index(self, field_names: 'Union[str, List[str]]', *, ordering_field_names: 'Optional[Union[str, List[str]]]' = None, replace: 'bool' = False, writer_heap_size: 'Optional[int]' = 1073741824, use_tantivy: 'bool' = False, tokenizer_name: 'Optional[str]' = None, with_position: 'bool' = False, base_tokenizer: 'BaseTokenizerType' = 'simple', language: 'str' = 'English', max_token_length: 'Optional[int]' = 40, lower_case: 'bool' = True, stem: 'Optional[bool]' = None, remove_stop_words: 'Optional[bool]' = None, custom_stop_words: 'Optional[List[str]]' = None, ascii_folding: 'bool' = True, ngram_min_length: 'int' = 3, ngram_max_length: 'int' = 3, prefix_only: 'bool' = False, block_size: 'int' = 128, document_granularity: 'DocumentGranularity' = <DocumentGranularity.ROW: 'row'>, wait_timeout: 'Optional[timedelta]' = None, name: 'Optional[str]' = None, exist_ok: 'bool' = False)` (name used in intelkb)

```text
Create a full-text search index on the table.

Warning - this API is highly experimental and is highly likely to change
in the future.

Parameters
----------
field_names: str or list of str
    The name of the field to index. Native FTS indexes can only be
    created on a single field at a time. To search over multiple text
    fields, create a separate FTS index for each field.
replace: bool, default False
    If True, replace the existing index if it exists. Note that this is
    not yet an atomic operation; the index will be temporarily
    unavailable while the new index is being created.
writer_heap_size: int, default 1GB
    Deprecated legacy Tantivy parameter. Any value other than the
    default raises an error.
ordering_field_names:
    Deprecated legacy Tantivy parameter. Setting this raises an error.
tokenizer_name: str, default "default"
    A compatibility alias for native tokenizer configs. Can be "raw",
    "default" or the 2 letter language code followed by "_stem". So
    for english it would be "en_stem". For new native FTS indexes, use
    ``base_tokenizer`` directly; ``tokenizer_name`` is a legacy
    compatibility alias and does not expose model-backed tokenizer names
    such as ``jieba/default`` or ``lindera/ipadic``.
use_tantivy: bool, default False
    Deprecated legacy Tantivy parameter. Setting this to True raises an
    error.
with_position: bool, default False
    If False, do not store the positions of the terms in the text.
    This can reduce
... (docstring cut; full text in the package source or upstream/)
```

#### `Table.create_index(self, metric: 'str' = 'l2', num_partitions: 'Optional[int]' = None, num_sub_vectors: 'Optional[int]' = None, vector_column_name: 'str' = 'vector', replace: 'bool' = True, accelerator: 'Optional[str]' = None, index_cache_size: 'Optional[int]' = None, num_bits: 'int' = 8, index_type: "Literal['IVF_FLAT', 'IVF_SQ', 'IVF_PQ', 'IVF_RQ', 'IVF_HNSW_SQ', 'IVF_HNSW_PQ', 'IVF_HNSW_FLAT']" = 'IVF_PQ', max_iterations: 'int' = 50, sample_rate: 'int' = 256, m: 'int' = 20, ef_construction: 'int' = 300, *, config: 'Optional[IndexConfigType]' = None, wait_timeout: 'Optional[timedelta]' = None, name: 'Optional[str]' = None, exist_ok: 'bool' = False, train: 'bool' = True, target_partition_size: 'Optional[int]' = None)`

```text
Create an index on a column.

This method supports both the new unified API and the legacy API
for backwards compatibility. The new API takes the column name as the
first positional argument and an index configuration object via
``config``; the legacy API takes the distance metric as the first
argument plus separate ``vector_column_name`` / ``num_partitions`` /
etc. parameters, and emits a ``DeprecationWarning``.

Parameters
----------
metric : str
    For new API: the column name to index.
    For legacy API: the distance metric ("l2", "cosine", "dot", "hamming").
config : IndexConfigType, optional
    The index configuration object. If provided, uses the new unified API.
    Can be one of: IvfFlat, IvfPq, IvfSq, IvfRq, HnswPq, HnswSq,
    BTree, Bitmap, LabelList, Fm, NGram, ZoneMap, RTree, ScalarPlugin, FTS.
replace : bool, default True
    Whether to replace an existing index on this column.
exist_ok : bool, default False
    Preserve the existing index with the requested or derived name.
    Takes precedence over replace and keeps its definition and build.
wait_timeout : timedelta, optional
    LanceDB Enterprise only: how long to wait for the index build to finish.
    If not set, the call returns once the build is scheduled.
name : str, optional
    Custom name for the index.
train : bool, default True
    Whether to train the index with existing data.

Notes
-----
On LanceDB Embedded tables the index is built before this method
returns. On LanceDB Enterprise tables it
... (docstring cut; full text in the package source or upstream/)
```

#### `Table.create_index_async(self, column: 'str', *, config: 'IndexConfigType', replace: 'Optional[bool]' = None, wait_timeout: 'Optional[timedelta]' = None, name: 'Optional[str]' = None, exist_ok: 'bool' = False, train: 'bool' = True) -> 'Job'`

```text
Create an index, returning a handle to the indexing job.

Takes the same arguments as :meth:`create_index`. The job may already
be complete when returned; callers must not assume the index exists
until :meth:`Job.wait` returns.

In LanceDB Enterprise, the returned job tracks this submission only if
the server returns a job ID. If it does not, the job is already
complete and does not wait for the background build; use
``wait_for_index`` and account for the replacement caveat described in
[create_index][lancedb.table.Table.create_index].
```

#### `Table.create_scalar_index(self, column: 'str', *, replace: 'bool' = True, index_type: 'ScalarIndexType' = 'BTREE', wait_timeout: 'Optional[timedelta]' = None, name: 'Optional[str]' = None, exist_ok: 'bool' = False)`

```text
Create a scalar index on a column.

Parameters
----------
column : str
    The column to be indexed.  Must be a boolean, integer, float,
    or string column.
replace : bool, default True
    Replace the existing index if it exists.
index_type: Literal["BTREE", "BITMAP", "LABEL_LIST"], default "BTREE"
    The type of index to create.
wait_timeout: timedelta, optional
    The timeout to wait if indexing is asynchronous.
name: str, optional
    The name of the index. If not provided, a default name will be generated.
Examples
--------

Scalar indices, like vector indices, can be used to speed up scans.  A scalar
index can speed up scans that contain filter expressions on the indexed column.
For example, the following scan will be faster if the column ``my_col`` has
a scalar index:

>>> import lancedb # doctest: +SKIP
>>> db = lancedb.connect("/data/lance") # doctest: +SKIP
>>> img_table = db.open_table("images") # doctest: +SKIP
>>> my_df = img_table.search().where("my_col = 7", # doctest: +SKIP
...                                  prefilter=True).to_pandas()

Scalar indices can also speed up scans containing a vector search and a
prefilter:

>>> import lancedb # doctest: +SKIP
>>> db = lancedb.connect("/data/lance") # doctest: +SKIP
>>> img_table = db.open_table("images") # doctest: +SKIP
>>> img_table.search([1, 2, 3, 4], vector_column_name="vector") # doctest: +SKIP
...     .where("my_col != 7", prefilter=True)
...     .to_pandas()

Scalar indices can only speed up scans for
... (docstring cut; full text in the package source or upstream/)
```

#### `Table.current_branch(self) -> 'Optional[str]'`

```text
The branch this table handle is scoped to, or ``None`` for ``main``.
```

#### `Table.delete(self, where: 'Union[str, Expr]') -> 'DeleteResult'` (name used in intelkb)

```text
Delete rows from the table.

This can be used to delete a single row, many rows, all rows, or
sometimes no rows (if your predicate matches nothing).

Parameters
----------
where: str or :class:`~lancedb.expr.Expr`
    The filter condition. Can be a SQL string or a type-safe
    :class:`~lancedb.expr.Expr` built with :func:`~lancedb.expr.col`
    and :func:`~lancedb.expr.lit`.

    The filter must not be empty, or it will error.

Returns
-------
DeleteResult
    An object containing the new version number of the table after deletion.

Examples
--------
>>> import lancedb
>>> data = [
...    {"x": 1, "vector": [1.0, 2]},
...    {"x": 2, "vector": [3.0, 4]},
...    {"x": 3, "vector": [5.0, 6]}
... ]
>>> db = lancedb.connect("./.lancedb")
>>> table = db.create_table("my_table", data)
>>> table.to_pandas()
   x      vector
0  1  [1.0, 2.0]
1  2  [3.0, 4.0]
2  3  [5.0, 6.0]
>>> table.delete("x = 2")
DeleteResult(num_deleted_rows=1, version=2)
>>> table.to_pandas()
   x      vector
0  1  [1.0, 2.0]
1  3  [5.0, 6.0]

If you have a list of values to delete, you can combine them into a
stringified list and use the `IN` operator:

>>> to_remove = [1, 5]
>>> to_remove = ", ".join([str(v) for v in to_remove])
>>> to_remove
'1, 5'
>>> table.delete(f"x IN ({to_remove})")
DeleteResult(num_deleted_rows=1, version=3)
>>> table.to_pandas()
   x      vector
0  3  [5.0, 6.0]
```

#### `Table.delta(self, from_version: 'int | str', to_version: 'Optional[int | str]' = None) -> "'TableDelta'"`

```text
Compare two persisted versions of this table on its current branch.

``from_version`` is exclusive and ``to_version`` is inclusive. Both
accept a version number (starting at 1) or a tag on the current branch.
Omitting ``to_version`` uses the version this handle currently sees,
including a time-travel checkout. Endpoints are resolved once when this
method is called, so moving a tag or advancing the table later does not
change the delta, and this table's checkout state is left untouched.

The returned [TableDelta][lancedb.table.TableDelta] streams inserted,
updated, upserted, and deleted rows. Those row-level readers require
stable row ids at both endpoints; create the table with
``storage_options={"new_table_enable_stable_row_ids": "true"}`` to
enable them. ``list_transactions()`` works without stable row ids.
Equal valid versions produce empty readers with the same schemas.

Reversed ranges, version 0, missing versions or tags, and tags from a
different branch are rejected. A row-level range that contains a
``Restore``, or whose transaction history is incomplete, is rejected
because the restored snapshot can retain older row-version metadata that
the delta readers would omit; recompute the checkpoint with a full
rescan and reinitialize it at the end version. Remote tables raise
``NotImplementedError``.

Parameters
----------
from_version: int | str
    The version or tag to compare from (exclusive).
to_version: int | str, optional
    The version or tag to compare to (inclusi
... (docstring cut; full text in the package source or upstream/)
```

#### `Table.drop_columns(self, columns: 'Iterable[str]') -> 'DropColumnsResult'`

```text
Drop columns from the table.

Local tables reject dropping source or vector columns used by an
embedding function with ValueError, preserving the embedding binding.

Parameters
----------
columns : Iterable[str]
    The names of the columns to drop.

Returns
-------
DropColumnsResult
    version: the new version number of the table dropping the columns.
```

#### `Table.drop_index(self, name: 'str') -> 'None'`

```text
Drop an index from the table.

Parameters
----------
name: str
    The name of the index to drop.

Notes
-----
This does not delete the index from disk, it just removes it from the table.
To delete the index, run [optimize][lancedb.table.Table.optimize]
after dropping the index.

Use [list_indices][lancedb.table.Table.list_indices] to find the names of
the indices.
```
- `embedding_functions` property: Get a mapping from vector column name to it's configured embedding function.

#### `Table.explain_cleanup(self, *, min_age_seconds: 'Optional[int]' = None) -> 'CleanupPlan'`

```text
Preview version deletion without submitting a job or deleting files.

Uses the same retention, branch and Ownership boundary as cleanup_async.
Estimates exclude auxiliary sweeps and reserve no snapshot for execution.
```

#### `Table.explain_prewarm_data(self, columns: 'Optional[List[str]]' = None, *, filter: 'Optional[str]' = None, concurrency: 'Optional[int]' = None, parameters: 'Optional[QueryParameters]' = None) -> 'PrewarmDataPlan'`

```text
Preview data prewarm without creating a warming job.

Accepts the same columns, filter, parameters, and concurrency as
``prewarm_data_async`` and uses the table handle's namespace and branch.
Requires LanceDB Enterprise with structured SQL previews, table Select,
and database/namespace Usage. Historical-version and Embedded handles
are unsupported.

Returns the source version, readable plan, and conservative pruning summary.
Unknown metrics remain None; selected ranges are not exact matching rows.
The preview reads metadata. A later submission plans its own snapshot.

Examples
--------
>>> plan = table.explain_prewarm_data(  # doctest: +SKIP
...     ["video"], filter="quality > $minimum", parameters={"minimum": 0.7})
>>> print(plan.pruning.selected_fragments)  # doctest: +SKIP
```

#### `Table.fetch_blob_files(self, column: 'str', row_ids: 'Union[list[int], pa.Array, pa.ChunkedArray, pa.Table]', *, buffer_size: 'Optional[int]' = None) -> "'list[Optional[BlobFile]]'"`

```text
Open lazy, seekable :class:`~lancedb._blob.BlobFile` handles.

LanceDB Embedded supports both legacy blob v1 and blob v2 columns.
Prefer this over :meth:`fetch_blobs` for large payloads. ``row_ids`` is
a ``list[int]``, an integer Arrow array or chunked array, or a query
``pyarrow.Table`` carrying row identity via ``_rowid`` or a
``_lance_row_id`` field on the blob descriptor. Null blob values return
``None``. LanceDB Enterprise requires server version 0.5.0 or newer.
``buffer_size`` controls sequential read-ahead in bytes (default 512 KiB).
Set it to 0 for sparse reads. Explicit range reads bypass this buffer.

On Enterprise clusters that enable direct Blob reads, eligible Blob V2
reads of at least 32 MiB may use short-lived object-store URLs.
Smaller reads go through LanceDB. Direct reads also require
network access to the object store, including endpoint routing, DNS,
TLS trust, and egress rules.
``_rowid`` values stay valid after compaction when the table has stable
row ids.
One missing or deleted row ID rejects the entire batch; no partial
handles are returned.

A query result table that carries snapshot metadata keeps the snapshot
that produced it on LanceDB Enterprise, so every returned handle reads
that snapshot. Metadata-free query results, including legacy server
responses, and plain lists are read from the table's current snapshot.
Partial snapshot metadata is rejected. A snapshot-bound handle fails
explicitly when the serving node cannot echo the query snapshot
ide
... (docstring cut; full text in the package source or upstream/)
```

#### `Table.fetch_blob_ranges(self, column: 'str', requests: 'Sequence[Sequence[int]]') -> 'pa.LargeBinaryArray'`

```text
Materialize row-specific byte ranges from a blob column.

LanceDB Embedded supports both legacy blob v1 and blob v2 columns.
Each request is a three-item ``(row_id, offset, length)`` sequence.
Requests may be repeated or reordered, including multiple ranges for
the same blob.
The result has the same length and order as ``requests``; null blobs
produce null slots and empty ranges on non-null blobs produce ``b""``.

``_rowid`` values stay valid after compaction when the table has stable
row ids.
One missing or deleted row ID rejects the entire batch; no partial
results are returned.

On Enterprise clusters that enable direct Blob reads, eligible Blob V2
ranges of at least 32 MiB may use short-lived object-store URLs.
Smaller ranges go through LanceDB. Direct reads also require
network access to the object store, including endpoint routing, DNS,
TLS trust, and egress rules.
Row IDs can be obtained from a query with ``with_row_id(True)``.
LanceDB Enterprise uses the batched endpoint when the server advertises
support, partitioning at 1024 ranges and 64 MiB, including individual
larger ranges. Older servers use descriptor queries and BlobFile range
reads. Both protocols read one exact branch and version without changing
the table's checkout. Errors from an advertised endpoint propagate without
switching protocols. The final output occupies memory.
```

#### `Table.fetch_blobs(self, column: 'str', row_ids: 'Union[list[int], pa.Array, pa.ChunkedArray, pa.Table]') -> 'pa.LargeBinaryArray'`

```text
Materialize full blob bytes for ``column`` at the given rows.

LanceDB Embedded supports both legacy blob v1 and blob v2 columns.
The result has the same length and order as ``row_ids``. Null blobs
produce null slots; valid empty blobs produce ``b""``.

``row_ids`` may be a list, an integer Arrow array or chunked array,
or a query table with row ids. ``_rowid`` values stay valid after
compaction when the table has stable row ids.
One missing or deleted row ID rejects the entire batch; no partial
results are returned.

A query result table that carries snapshot metadata keeps the snapshot
that produced it on LanceDB Enterprise. A query result without that
metadata, including a legacy query response, and a plain list are read
from the table's current snapshot; keep the source unchanged between
selection and fetching. Partial snapshot metadata is rejected. Row
positions are not row IDs: to read by position, call
``table.take_offsets(offsets, with_row_id=True)`` first and pass the
resulting ``_rowid`` values.

On Enterprise clusters that enable direct Blob reads, eligible Blob V2
values of at least 32 MiB may use short-lived object-store URLs.
Smaller values go through LanceDB. Direct reads also require
network access to the object store, including endpoint routing, DNS,
TLS trust, and egress rules.
Blobs inside lists cannot be fetched by row id yet.

LanceDB Enterprise limits each request to 1024 row IDs and 64 MiB of blob
bytes. The client splits requests automatically and read
... (docstring cut; full text in the package source or upstream/)
```

#### `Table.function_errors(self, job_id: 'Optional[str]' = None, column: 'Optional[str]' = None, limit: 'Optional[int]' = None, history: 'bool' = False, page_token: 'Optional[str]' = None) -> "'FunctionErrors'"`

```text
The per-row errors Function refreshes recorded on this table.

A refresh running under a skip policy records each row it skipped.
On servers advertising workflow version 1 or later, the default lists
current unresolved failures, deduplicated by row and Function column,
with attempt counts and first/last failure times. ``history=True``
returns retained observations, including repaired failures. Older servers
keep their legacy listing behavior and reject explicit history requests.
LanceDB Enterprise only; reading errors needs table read access because
messages can include the input that failed.

Parameters
----------
job_id: str, optional
    Only errors recorded by this job.
column: str, optional
    Only errors on this column.
limit: int, optional
    At most this many records (server default 10000, cap 100000).
history: bool, default False
    Include retained historical errors instead of current failures.
    Requires Enterprise workflow version 1 or later. Historical records
    cannot be used with the current-input ``rows()`` helper.
page_token: str, optional
    Empty starts retained history, including repaired rows, for an exact
    job_id. Continue with the response's
    page_token until it is None, keeping all filters unchanged.

Returns
-------
FunctionErrors
    ``records``, ``fragments`` and ``truncated``, the last saying
    whether the listing stopped at its limit.

Each record identifies its row with ``fragment_id``, ``row_offset``,
the physical ``row_address``
... (docstring cut; full text in the package source or upstream/)
```

#### `Table.function_provenance(self, column: 'str', *, limit: 'Optional[int]' = None, version: 'Optional[int]' = None) -> 'FunctionProvenance'`

```text
Read each returned row's producing Function version and job.

``version`` selects a table snapshot. Check ``truncated`` before treating
the returned records as a complete snapshot. LanceDB Enterprise only.
```

#### `Table.get_table_overrides(self) -> 'dict[str, Any]'`

```text
Read Enterprise table overrides for this table.

Table overrides configure Enterprise-managed background behavior such as
automatic compaction, cleanup, and reindex execution. This method is
supported only on remote Enterprise tables.
```
- `id` property (name used in intelkb): Return the full identifier of the table (namespace$name).

#### `Table.index_stats(self, index_name: 'str') -> 'Optional[IndexStatistics]'` (name used in intelkb)

```text
Retrieve statistics about an index

Parameters
----------
index_name: str
    The name of the index to retrieve statistics for

Returns
-------
IndexStatistics or None
    The statistics about the index. Returns None if the index does not exist.
```

#### `Table.infer_tokenizer_configs(tokenizer_name: 'str') -> 'dict'`


#### `Table.list_indices(self) -> 'Iterable[IndexConfig]'`

```text
List all indices that have been created with
[Table.create_index][lancedb.table.Table.create_index]

On LanceDB Enterprise tables, an index whose build hasn't finished may
be missing (vector indices) or listed with 0 indexed rows (scalar and
FTS indices), and ``num_unindexed_rows`` may be ``None``. Use
[wait_for_index][lancedb.table.Table.wait_for_index] to wait until an
index is ready.
```

#### `Table.list_versions(self) -> 'List[Dict[str, Any]]'`

```text
List all versions of the table
```

#### `Table.merge_insert(self, on: 'Union[str, Iterable[str]]') -> 'LanceMergeInsertBuilder'`

```text
Returns a [`LanceMergeInsertBuilder`][lancedb.merge.LanceMergeInsertBuilder]
that can be used to create a "merge insert" operation

This operation can add rows, update rows, and remove rows all in a single
transaction. It is a very generic tool that can be used to create
behaviors like "insert if not exists", "update or insert (i.e. upsert)",
or even replace a portion of existing data with new data (e.g. replace
all data where month="january")

The merge insert operation works by combining new data from a
**source table** with existing data in a **target table** by using a
join.  There are three categories of records.

"Matched" records are records that exist in both the source table and
the target table. "Not matched" records exist only in the source table
(e.g. these are new data) "Not matched by source" records exist only
in the target table (this is old data)

The builder returned by this method can be used to customize what
should happen for each category of data.

Please note that the data may appear to be reordered as part of this
operation.  This is because updated rows will be deleted from the
dataset and then reinserted at the end with the new values.

Parameters
----------

on: Union[str, Iterable[str]]
    A column (or columns) to join on.  This is how records from the
    source table and target table are matched.  Typically this is some
    kind of key or id column.  Passing several columns matches on the
    composite key: a source row updates a target row only
... (docstring cut; full text in the package source or upstream/)
```

#### `Table.migrate_v2_manifest_paths(self)`

```text
Migrate the manifest paths to the new format.

This will update the manifest to use the new v2 format for paths.

This function is idempotent, and can be run multiple times without
changing the state of the object store.

!!! danger

    This should not be run while other concurrent operations are happening.
    And it should also run until completion before resuming other operations.

You can use
[Table.uses_v2_manifest_paths][lancedb.table.Table.uses_v2_manifest_paths]
to check if the table is already using the new path style.
```
- `name` property (name used in intelkb): The name of this Table
- `namespace` property: Return the namespace path of the table (empty for the root namespace).

#### `Table.open_blob_file(self, descriptor: 'Union[dict, pa.StructScalar, None]', *, buffer_size: 'Optional[int]' = None) -> 'Optional[BlobFile]'`

```text
Open a seekable file from a SQL ``blob_descriptor`` result.

Accepts the descriptor dictionary or an Arrow struct scalar. Its source
pins the table version, branch, column and row identity, so opening does
not change this table's checkout. Null descriptors return ``None``.
Payload bytes load only when the returned handle is read. An external
blob with an unspecified size may require a metadata request on opening.
``buffer_size`` controls sequential read-ahead (default 512 KiB; 0 disables).

'''python
rows = db.execute_query(
    "SELECT blob_descriptor(video) AS video FROM videos"
).read_all()
with videos.open_blob_file(rows["video"][0]) as video:
    header = video.read(4096)
'''
```

#### `Table.open_blob_files(self, descriptors: 'Iterable', *, buffer_size: 'Optional[int]' = None) -> 'Iterator[Optional[BlobFile]]'`

```text
Iterate over lazy files from descriptor dictionaries or Arrow scalars.

Accepts an Arrow array/chunked array or any iterable. Opens each handle
as iteration advances, preserving input order and nulls as ``None``.
Close each non-null handle after use, normally with a ``with`` block.

'''python
for video in videos.open_blob_files(rows["video"]):
    if video is not None:
        with video:
            header = video.read(4096)
'''
```

#### `Table.optimize(self, *, cleanup_older_than: 'Optional[timedelta]' = None, delete_unverified: 'bool' = False, retrain: 'bool' = False, compaction_options: 'Optional[CompactionOptions]' = None)` (name used in intelkb)

```text
Optimize the on-disk data and indices for better performance.

.. note::

    On a LanceDB Enterprise (remote) table, only compaction is
    currently supported. Pruning old versions and index optimization
    are silently skipped there instead of being attempted, so this
    call returns successfully, with zeroed pruning statistics, once
    the compaction job has been submitted; it does not wait for that
    job to finish. Remote compaction supports per-job
    ``target_rows_per_fragment``, ``max_source_rows``, ``io_buffer_size``,
    and ``batch_size``. Omitted fields inherit table tuning, then
    deployment/built-in defaults. Other non-default compaction settings raise
    ``NotImplementedError`` before submission. The server must support
    these SQL options; older-server errors are propagated without
    dropping the requested settings.

Modeled after ``VACUUM`` in PostgreSQL.

Optimization covers three operations:

 * Compaction: Merges small files into larger ones
 * Prune: Removes old versions of the dataset
 * Index: Optimizes the indices, adding new data to existing indices

Parameters
----------
cleanup_older_than: timedelta, optional default 7 days
    All files belonging to versions older than this will be removed.  Set
    to 0 days to remove all versions except the latest.  The latest version
    is never removed.

    .. warning::

        Setting this to 0 deletes the data files of every older
        version, so any other reader or writer still using an o
... (docstring cut; full text in the package source or upstream/)
```

#### `Table.prewarm_data(self, columns: 'Optional[List[str]]' = None, *, filter: 'Optional[str]' = None, concurrency: 'Optional[int]' = None, parameters: 'Optional[QueryParameters]' = None) -> 'None'`

```text
Submit remote data prewarm and return after acceptance.

Omitted or empty ``columns`` warm all fields. ``filter`` is a single
SQL predicate for conservative metadata pruning; ``concurrency`` is
a positive per-executor integer, or omitted for the server default.
The table handle supplies the namespace and branch. Requires a
compatible SQL PREWARM server and Flight SQL connectivity.

The operation continues in the background. Use
[prewarm_data_async][lancedb.table.Table.prewarm_data_async] to retain
the job handle and wait for completion.

Examples
--------
>>> table.prewarm_data(  # doctest: +SKIP
...     ["payload"], filter="quality > 0.7", concurrency=4)
```

#### `Table.prewarm_data_async(self, columns: 'Optional[List[str]]' = None, *, filter: 'Optional[str]' = None, concurrency: 'Optional[int]' = None, parameters: 'Optional[QueryParameters]' = None) -> 'Job[PrewarmDataResult]'`

```text
Submit a remote data-cache prewarm and return its durable job.

Requires a compatible SQL PREWARM server and Flight SQL connectivity.
The table handle supplies the branch and namespace. ``columns`` uses
Lance field paths; an omitted/empty list warms all columns. ``filter``
is one SQL predicate for conservative metadata pruning, not a row scan.
``parameters`` binds ``$1``/``$name`` values using a sequence, mapping,
or one-row Arrow batch/table. Values are sent separately from SQL.
``concurrency`` is a positive per-executor integer. Historical-version
handles are unsupported; call ``checkout_latest()`` first.

Submission requires table Select and database/namespace Usage under
Standard authorization. Status/wait use the generic HTTP job API;
events and cancellation have their own privileges. Unsupported servers
are not retried through REST or with settings removed.

Returns once accepted. ``job.wait()`` waits for warming to finish and
returns [PrewarmDataResult][lancedb.prewarm.PrewarmDataResult].
Save ``job.id()`` to resume with ``db.open_job(id)``. A wait timeout does
not cancel the operation. After ``job.checkout_latest()``,
``job.spec()["table_version"]`` identifies the pinned source version.

Examples
--------
>>> job = table.prewarm_data_async(  # doctest: +SKIP
...     ["video"], filter="quality > $min", parameters={"min": 0.7},
...     concurrency=4)
>>> job.wait()  # doctest: +SKIP
```

#### `Table.quarantine_failed(self, column: 'str', *, error_type: 'Optional[str]' = None, job_id: 'Optional[str]' = None, after_attempts: 'Optional[int]' = None, quarantined: 'bool' = True) -> 'int'`

```text
Quarantine current failures, or release them with ``quarantined=False``.

Normal and automatic refreshes skip quarantined rows. ``after_attempts``
restricts the selection to rows with at least that many failed calls.
Returns the number of selected rows. LanceDB Enterprise only.
```

#### `Table.refresh_column(self, column: 'str', *, where: 'Optional[str]' = None, batch_size: 'Optional[int]' = None, max_concurrency: 'Optional[int]' = None, publication_interval_rows: 'Optional[int]' = None, total_cpu_millis: 'Optional[int]' = None, total_memory_bytes: 'Optional[int]' = None, supervisor_resources: 'Optional[Dict[str, int]]' = None, planning_workers: 'Optional[Dict[str, Any]]' = None, gpu_class: 'Optional[str]' = None, gpu_count: 'Optional[int]' = None, total_gpu_count: 'Optional[int]' = None, retry_policy: 'Optional[FunctionRetryPolicy]' = None, error_policy: "Optional[Literal['fail', 'skip']]" = None, max_failed_fraction: 'Optional[float]' = None, max_failed_rows: 'Optional[int]' = None, row_timeout_seconds: 'Optional[float]' = None, init_timeout_seconds: 'Optional[float]' = None, num_workers: 'Optional[int]' = None, max_job_attempts: 'Optional[int]' = None, max_executor_processes_per_worker: 'Optional[int]' = None, retry_errors: 'bool' = False, retry_job_id: 'Optional[str]' = None, retry_error_type: 'Optional[str]' = None, include_quarantined: 'bool' = False, function_version: 'Optional[str]' = None, recompute: "Optional[Literal['failed', 'all', 'none']]" = None) -> "'RefreshColumnResult'"`

```text
Fill the rows of a computed column that hold no value yet.

Local refresh requires the ``experimental-functions`` Cargo feature
in a source build. Published packages leave it disabled.

Declared with ``add_columns(computed=...)``, a column starts empty and
gets its values here. Rows appended since the last refresh are filled
by the next one, and rows whose inputs changed since they were computed
are recomputed; everything else is left as it is.

Supported for local tables only. For remote tables, a refresh runs as
a server job, through
[`refresh_column_async`][lancedb.table.Table.refresh_column_async].

Parameters
----------
column: str
    The name of the computed column to fill.
where: str, optional
    SQL filter selecting the rows to refresh, as in ``REFRESH COLUMN
    ... WHERE``. Unfilled rows outside it stay unfilled. LanceDB
    Enterprise only; local refreshes reject this option.
batch_size: int, optional
    Maximum rows per Function call on the remote server. Must be
    greater than zero. None uses the server default. Has no effect on
    local expression-backed columns.
max_concurrency: int, optional
    Override the registered Function's maximum concurrent user-code
    calls for this logical execution. Must be between 1 and
    4294967295. None uses the registration default. This is not an
    account-wide quota. LanceDB Enterprise only; local refreshes
    reject this option.
publication_interval_rows: int, optional
    Opt-in publication threshold for complet
... (docstring cut; full text in the package source or upstream/)
```

#### `Table.refresh_column_async(self, column: 'str', *, where: 'Optional[str]' = None, batch_size: 'Optional[int]' = None, max_concurrency: 'Optional[int]' = None, publication_interval_rows: 'Optional[int]' = None, total_cpu_millis: 'Optional[int]' = None, total_memory_bytes: 'Optional[int]' = None, supervisor_resources: 'Optional[Dict[str, int]]' = None, planning_workers: 'Optional[Dict[str, Any]]' = None, gpu_class: 'Optional[str]' = None, gpu_count: 'Optional[int]' = None, total_gpu_count: 'Optional[int]' = None, retry_policy: 'Optional[FunctionRetryPolicy]' = None, error_policy: "Optional[Literal['fail', 'skip']]" = None, max_failed_fraction: 'Optional[float]' = None, max_failed_rows: 'Optional[int]' = None, row_timeout_seconds: 'Optional[float]' = None, init_timeout_seconds: 'Optional[float]' = None, num_workers: 'Optional[int]' = None, max_job_attempts: 'Optional[int]' = None, max_executor_processes_per_worker: 'Optional[int]' = None, retry_errors: 'bool' = False, retry_job_id: 'Optional[str]' = None, retry_error_type: 'Optional[str]' = None, include_quarantined: 'bool' = False, function_version: 'Optional[str]' = None, recompute: "Optional[Literal['failed', 'all', 'none']]" = None) -> 'Job[RefreshColumnJobResult]'`

```text
Like :meth:`refresh_column`, but returns a handle to the refresh job
instead of blocking until it completes.

Local refresh requires a source build with ``experimental-functions``.
Remote jobs do not require this feature.

The job may already be complete when returned; callers must not assume
the column is filled until :meth:`Job.wait` returns. Invalid input --
an unknown column, or one that is not computed -- raises here rather
than failing the job. For local tables, the job runs in-process; for
remote tables, it is the server's backfill job.

Parameters
----------
column: str
    The name of the computed column to fill.
where: str, optional
    SQL filter selecting the rows to refresh, as in ``REFRESH COLUMN
    ... WHERE``. Unfilled rows outside it stay unfilled. LanceDB
    Enterprise only; local refreshes reject this option.
batch_size: int, optional
    Maximum rows per Function call on the remote server. Must be
    greater than zero. None uses the server default. Lower this for
    slow Functions to stay within the executor's per-call deadline.
    Has no effect on local expression-backed columns.
max_concurrency: int, optional
    Override the registered Function's maximum concurrent user-code
    calls for this logical execution. Must be between 1 and
    4294967295. None uses the registration default. This is not an
    account-wide quota. LanceDB Enterprise only; local refreshes
    reject this option.
publication_interval_rows: int, optional
    Opt-in publicatio
... (docstring cut; full text in the package source or upstream/)
```

#### `Table.replace_field_metadata(self, field_name: 'str', new_metadata: 'Dict[str, str]')`

```text
Replace all metadata of a field in the schema.

.. deprecated:: 0.33.1
    Use [update_field_metadata][lancedb.table.Table.update_field_metadata]
    with ``replace=True`` instead.

Parameters
----------
field_name: str
    The name of the field whose metadata is replaced.
new_metadata: dict
    The new metadata, replacing all existing keys.


.. deprecated:: 0.33.1 Use update_field_metadata() instead.
```

#### `Table.reset_table_overrides(self) -> 'dict[str, Any]'`

```text
Clear Enterprise table overrides for this table.
```

#### `Table.restore(self, version: 'Optional[Union[int, str]]' = None)` (name used in intelkb)

```text
Restore a version of the table. This is an in-place operation.

This creates a new version where the data is equivalent to the
specified previous version. Data is not copied (as of python-v0.2.1).

Parameters
----------
version : int or str, default None
    The version number or version tag to restore.
    If unspecified then restores the currently checked out version.
    If the currently checked out version is the
    latest version then this is a no-op.
```

#### `Table.resume_refresh(self, job_id: 'str') -> 'Job[RefreshColumnJobResult]'`

```text
Resume a failed Function refresh on this table's current branch.

Returns the successor job. Call its ``wait()`` method for the refresh
result. Requires LanceDB Enterprise.
```

#### `Table.retry_failed(self, column: 'str', *, error_type: 'Optional[str]' = None, job_id: 'Optional[str]' = None, include_quarantined: 'bool' = False, function_version: 'Optional[str]' = None, **options: 'Any') -> 'Job[RefreshColumnJobResult]'`

```text
Start a job for exactly the current failed rows.

Stable row identities survive compaction. Set ``function_version`` to
upgrade and retry failures atomically. ``include_quarantined=True``
explicitly releases quarantined rows before retrying them.

>>> job = table.retry_failed("sharpness")  # doctest: +SKIP
>>> result = job.wait()  # doctest: +SKIP
```
- `schema` property (name used in intelkb): The [Arrow Schema](https://arrow.apache.org/docs/python/api/datatypes.html#) of this Table

#### `Table.search(self, query: "Optional[Union[VEC, str, 'PIL.Image.Image', Tuple, FullTextQuery]]" = None, vector_column_name: 'Optional[str]' = None, query_type: 'QueryType' = 'auto', ordering_field_name: 'Optional[str]' = None, fts_columns: 'Optional[Union[str, List[str]]]' = None, fast_search: 'Optional[bool]' = None, *, operator: "Optional[Union[FullTextOperator, Literal['AND', 'OR']]]" = None) -> 'LanceQueryBuilder'` (name used in intelkb)

```text
Create a search query to find the nearest neighbors
of the given query vector. We currently support [vector search](https://lancedb.com/docs/search/vector-search/)
and [full-text search](https://lancedb.com/docs/search/full-text-search/).

All query options are defined in
[LanceQueryBuilder][lancedb.query.LanceQueryBuilder].

Examples
--------
>>> import lancedb
>>> db = lancedb.connect("./.lancedb")
>>> data = [
...    {"original_width": 100, "caption": "bar", "vector": [0.1, 2.3, 4.5]},
...    {"original_width": 2000, "caption": "foo",  "vector": [0.5, 3.4, 1.3]},
...    {"original_width": 3000, "caption": "test", "vector": [0.3, 6.2, 2.6]}
... ]
>>> table = db.create_table("my_table", data)
>>> query = [0.4, 1.4, 2.4]
>>> (table.search(query)
...     .where("original_width > 1000", prefilter=True)
...     .select(["caption", "original_width", "vector"])
...     .limit(2)
...     .to_pandas())
  caption  original_width           vector  _distance
0     foo            2000  [0.5, 3.4, 1.3]   5.220000
1    test            3000  [0.3, 6.2, 2.6]  23.089996

Parameters
----------
query: list/np.ndarray/str/PIL.Image.Image, default None
    The targeted vector to search for.

    - *default None*.
    Acceptable types are: list, np.ndarray, PIL.Image.Image

    - If None then the select/where/limit clauses are applied to filter
    the table
vector_column_name: str, optional
    The name of the vector column to search.

    The vector column needs to be a pyarrow fixed size list
... (docstring cut; full text in the package source or upstream/)
```

#### `Table.stats(self) -> 'TableStatistics'` (name used in intelkb)

```text
Retrieve table and fragment statistics.
```
- `tags` property: Tag management for the table.

#### `Table.take_offsets(self, offsets: 'list[int]', *, with_row_id: 'bool' = False, preserve_order: 'bool' = False) -> 'LanceTakeQueryBuilder'`

```text
Take a list of offsets from the table.

Offsets are 0-indexed and relative to the current version of the table.  Offsets
are not stable.  A row with an offset of N may have a different offset in a
different version of the table (e.g. if an earlier row is deleted).

Offsets are mostly useful for sampling as the set of all valid offsets is easily
known in advance to be [0, len(table)).

By default, no guarantees are made regarding the order in which results
are returned. Repeated offsets produce repeated rows, which makes this
method suitable for sampling with replacement. Set ``preserve_order=True``
to return found rows in input order, including repeated offsets. Missing
non-negative offsets are omitted. Negative offsets are rejected and are
not Python-style relative indices. ``preserve_order`` cannot be combined
with an explicit ``order_by``.

Parameters
----------
offsets: list[int]
    The offsets to take.
with_row_id: bool, default False
    If True, include the "_rowid" column in the results.
preserve_order: bool, default False
    If True, return found rows in input order. Rust take queries apply
    limit/offset after restoration; Python take builders and Query
    conversion do not expose pagination.

Returns
-------
LanceTakeQueryBuilder
    A query builder that can be executed to get the rows at the given
    offsets.
```

#### `Table.take_row_ids(self, row_ids: 'list[int]', *, with_row_id: 'bool' = False) -> 'LanceTakeQueryBuilder'`

```text
Take a list of row ids from the table.

Row ids are not stable and are relative to the current version of the table.
They can change due to compaction and updates.

Results follow the requested row-id order. Repeated IDs produce repeated
rows; missing or deleted IDs are omitted. This also applies to remote tables.

Unlike offsets, row ids are not 0-indexed and no assumptions should be made
about the possible range of row ids.  In order to use this method you must
first obtain the row ids by scanning or searching the table.

Even so, row ids are more stable than offsets and can be useful in some
situations.

There is an ongoing effort to make row ids stable which is tracked at
https://github.com/lancedb/lancedb/issues/1120

Parameters
----------
row_ids: list[int]
    The row ids to take.
with_row_id: bool, default False
    If True, include the "_rowid" column in the results.

Returns
-------
LanceTakeQueryBuilder
    A query builder that can be executed to get the rows.
```

#### `Table.to_arrow(self, *, blob_mode: 'BlobMode' = 'lazy') -> 'pa.Table'` (name used in intelkb)

```text
Return the table as a pyarrow Table.

Parameters
----------
blob_mode: str, default "lazy"
    ``"lazy"`` returns blob v2 descriptors that carry the row id
    ``fetch_blobs`` reads. ``"descriptions"`` returns them without it.
    ``"bytes"`` returns payload bytes for supported row-addressable blob
    columns and raises for blobs inside lists.

Returns
-------
pa.Table
```

#### `Table.to_lance(self, **kwargs) -> 'lance.LanceDataset'`

```text
Return a LanceDB Embedded table as a lance.LanceDataset.

LanceDB Enterprise tables cannot be opened as Lance datasets by the
client. Use
``table.search().to_arrow()`` to read them through the server.

Returns
-------
lance.LanceDataset
```

#### `Table.to_pandas(self, blob_mode: 'BlobMode' = 'lazy', **kwargs) -> "'pandas.DataFrame'"`

```text
Return the table as a pandas DataFrame.

Parameters
----------
blob_mode: str, default "lazy"
    Controls how blob columns are returned for backends that support
    Lance blob-aware pandas conversion.
**kwargs
    Forwarded to PyArrow / Lance pandas conversion.

Returns
-------
pd.DataFrame
```

#### `Table.to_polars(self, batch_size=None) -> "'pl.LazyFrame'"`

```text
Return the table as a Polars LazyFrame.

In LanceDB Enterprise, use ``table.search().to_polars()`` to convert query
results to a Polars DataFrame.

Parameters
----------
batch_size: int, optional
    Passed to Polars as the maximum row count for scanned PyArrow
    record batches.

Note
----
The Polars streaming engine is not supported because it does not currently
implement Python PyArrow dataset scans. Use the default engine when collecting
this LazyFrame.

Returns
-------
polars.LazyFrame
```

#### `Table.tokenize(self, query: 'str', *, column: 'Optional[str]' = None, index_name: 'Optional[str]' = None) -> 'Iterable[FtsToken]'`

```text
Tokenize a query using the tokenizer configured on an FTS index.

Specify exactly one of ``column`` or ``index_name``.

Model-backed tokenizers such as ``jieba/*`` and ``lindera/*`` are
rebuilt in the client process from index metadata. In LanceDB Enterprise,
this means the same tokenizer model files must also exist locally
(under ``LANCE_LANGUAGE_MODEL_HOME``) and must match the files the
server uses. A mismatch cannot be detected: the returned tokens may
differ from what the server's index produces. If the model files are
missing, an error naming the tokenizer is raised.
```

#### `Table.update(self, where: 'Optional[Union[str, Expr]]' = None, values: 'Optional[dict]' = None, *, values_sql: 'Optional[Dict[str, str]]' = None) -> 'UpdateResult'` (name used in intelkb)

```text
This can be used to update zero to all rows depending on how many
rows match the where clause. If no where clause is provided, then
all rows will be updated.

Either `values` or `values_sql` must be provided. You cannot provide
both.

Embeddings are not computed by this method. Updating an embedding source
column requires providing all associated vector columns in the same call;
otherwise a ValueError is raised. Use `merge_insert` to recompute embeddings
automatically.

Parameters
----------
where: str or [Expr][lancedb.expr.Expr], optional
    The filter condition. Can be a SQL string or a type-safe
    [Expr][lancedb.expr.Expr] built with [col][lancedb.expr.col] and
    [lit][lancedb.expr.lit]. The filter must not be empty, or it will
    error.
values: dict, optional
    The values to update. The keys are the column names and the values
    are the values to set.
values_sql: dict, optional
    The values to update, expressed as SQL expression strings. These can
    reference existing columns. For example, {"x": "x + 1"} will increment
    the x column by 1.

Returns
-------
UpdateResult
    - rows_updated: The number of rows that were updated
    - version: The new version number of the table after the update

Examples
--------
>>> import lancedb
>>> from lancedb.expr import col
>>> import pandas as pd
>>> data = pd.DataFrame({"x": [1, 2, 3], "vector": [[1.0, 2], [3, 4], [5, 6]]})
>>> db = lancedb.connect("./.lancedb")
>>> table = db.create_table("my_table", data)
>>> tabl
... (docstring cut; full text in the package source or upstream/)
```

#### `Table.update_field_metadata(self, *updates: 'dict[str, Any]') -> 'UpdateFieldMetadataResult'`

```text
Update per-field (column) metadata.

Parameters
----------
updates : dict
    One or more dicts, each with:

    - "path": str — dot-path to the field (e.g. "embedding" or "a.b.c").
    - "metadata": dict[str, str | None] — keys to set; a value of ``None``
      deletes that key.
    - "replace": bool, optional — replace the field's whole metadata map
      instead of merging (default False).

    The following keys are treated specially, by convention, and should
    be used when appropriate:

    - "lancedb:description": for a human-readable description of a field.
    - ``"lancedb:tag:<name>"`` for a user-defined key-value tag, where the
        suffix names the tag category; e.g. "lancedb:tag:model": "clip".
    - "lancedb:status" for status options ("production", "candidate",
        "deprecated", "archived") to designate the current life cycle
        state of this column.

Returns
-------
UpdateFieldMetadataResult
    version: the new table version after the update.
```

#### `Table.update_table_overrides(self, **overrides: 'Any') -> 'dict[str, Any]'`

```text
Merge Enterprise table overrides into the current table overrides.

Fetches the current overrides, recursively merges nested objects locally,
then sends the complete replacement using REST PUT. Other values replace
existing values; unrelated fields from the read snapshot are preserved.
This read-modify-write is not atomic: concurrent edits can be overwritten,
even to unrelated fields. Coordinate writers when concurrent edits must
be preserved. An empty update only reads and returns the current overrides.

Unlike this SDK method, CLI ``set`` and REST PUT replace the overrides
object without merging. Use ``reset_table_overrides()`` to clear all
overrides. Supported only on remote Enterprise tables.
```

#### `Table.upgrade_column(self, column: 'str', *, version: 'str', recompute: "Literal['failed', 'all', 'none']" = 'all', **options: 'Any') -> 'Job[RefreshColumnJobResult]'`

```text
Upgrade a Function binding while keeping its columns available.

``failed`` recomputes current failures, ``all`` recomputes all live rows,
and ``none`` preserves existing values. New and changed rows use the new
version; ``function_provenance`` identifies each value's producing version.
```

#### `Table.uses_v2_manifest_paths(self) -> 'bool'`

```text
Check if the table is using the new v2 manifest paths.

Returns
-------
bool
    True if the table is using the new v2 manifest paths, False otherwise.
```
- `version` property (name used in intelkb): The version of this Table

#### `Table.wait_for_index(self, index_names: 'Iterable[str]', timeout: 'timedelta' = datetime.timedelta(seconds=300)) -> 'None'`

```text
Wait for indexing to complete for the given index names.
This will poll the table until all the indices are fully indexed,
or raise a timeout exception if the timeout is reached.

Parameters
----------
index_names: str
    The name of the indices to poll
timeout: timedelta
    Timeout to wait for asynchronous indexing. The default is 5 minutes.
```

#### `Table.wait_fresh(self, column: 'str', timeout: 'Optional[timedelta]' = None) -> 'FunctionColumnStatus'`

```text
Poll until the column has no stale or never-computed rows.

Rows already failed remain visible in the returned status and do not
keep this method waiting. The method never submits or cancels work.
Transport errors and unrecoverable status-evidence errors propagate.
A typed finalization-pending response is retried; arbitrary failure
responses are not.
```

### `lancedb.materialized_view.MaterializedView` (class)

Source: `lancedb/materialized_view.py:297`.

Signature: `MaterializedView(table: "'LanceTable'")`

```text
Synchronous variant of
[AsyncMaterializedView][lancedb.materialized_view.AsyncMaterializedView].
```

Public members:


#### `MaterializedView.__init__(self, table: "'LanceTable'")` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```
- `definition` property: The query that defines the view.
- `name` property (name used in intelkb)

#### `MaterializedView.refresh(self, *, full: 'bool' = False, source_version: 'Optional[int]' = None, total_cpu_millis: 'Optional[int]' = None, total_memory_bytes: 'Optional[int]' = None, total_gpu_count: 'Optional[int]' = None, gpu_class: 'Optional[str]' = None, gpu_count: 'Optional[int]' = None) -> "'RefreshMaterializedViewResult'"` (name used in intelkb)

```text
Recompute the view from its source. See
[AsyncMaterializedView.refresh][lancedb.materialized_view.AsyncMaterializedView.refresh].
```

#### `MaterializedView.refresh_async(self, *, full: 'bool' = False, source_version: 'Optional[int]' = None, total_cpu_millis: 'Optional[int]' = None, total_memory_bytes: 'Optional[int]' = None, total_gpu_count: 'Optional[int]' = None, gpu_class: 'Optional[str]' = None, gpu_count: 'Optional[int]' = None) -> "'Job[RefreshMaterializedViewResult]'"`

```text
Submit a refresh and return its job without waiting.

See
[AsyncMaterializedView.refresh_async][lancedb.materialized_view.AsyncMaterializedView.refresh_async].
```
- `table` property (name used in intelkb): The view, as the table it is.

### `lancedb.job.Job` (class)

Source: `lancedb/job.py:995`.

Signature: `Job(inner: Optional[lancedb.job.AsyncJob[~T]])`

```text
Synchronous counterpart of `AsyncJob` with the same result type.

Call ``state()``, ``result()``, ``failure()`` and ``spec()`` to read the
cached record after ``job.checkout_latest()`` refreshes it holistically.
``events()`` makes a separate live request for event history.
```

Public members:


#### `Job.__init__(self, inner: Optional[lancedb.job.AsyncJob[~T]])` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `Job.attempt(self) -> Optional[int]`

```text
One-based attempt ordinal.

See [AsyncJob.attempt()][lancedb.job.AsyncJob.attempt].
```

#### `Job.cancel(self)`

```text
Request cancellation. Cancelling a finished operation is a no-op.
```

#### `Job.capture_profile(self, worker_id: str, *, kind: Literal['cpu', 'gpu', 'memory'] = 'cpu', duration: Optional[datetime.timedelta] = None, session_slot: int = 0) -> lancedb.profiling.FunctionProfile`

```text
Request a profile of a running Enterprise Function worker session.

See [AsyncJob.capture_profile][lancedb.job.AsyncJob.capture_profile] for
kinds, recording windows, permissions and runtime requirements.

>>> from datetime import timedelta
>>> profile = job.capture_profile(  # doctest: +SKIP
...     "worker-id", kind="cpu", duration=timedelta(seconds=10)
... )
>>> job.wait_for_profile(profile.profile_id)  # doctest: +SKIP
>>> job.export_profile(  # doctest: +SKIP
...     profile.profile_id, "cpu.speedscope.json"
... )
```

#### `Job.checkout_latest(self) -> None`

```text
Refresh this handle's cached state and complete job record together.

Updates this handle in place and returns ``None`` without waiting for
completion. See
[AsyncJob.checkout_latest()][lancedb.job.AsyncJob.checkout_latest]
for refreshed fields and availability. ``refresh()`` remains available
with the same behavior.

Examples
--------
>>> job.checkout_latest()  # doctest: +SKIP
>>> print(job.state(), job.result(), job.failure())  # doctest: +SKIP
```

#### `Job.creation_ms(self) -> Optional[int]`

```text
Return the cached creation time in epoch milliseconds.

See [AsyncJob.creation_ms()][lancedb.job.AsyncJob.creation_ms].
```

#### `Job.events(self, *, limit: Optional[int] = None, filter: Optional[str] = None, page_token: Optional[str] = None) -> 'pa.Table'`

```text
This job's recorded lifecycle events.

See :meth:`AsyncJob.events`.
```

#### `Job.execution_epoch(self) -> Optional[int]`

```text
Execution fencing token.

See [AsyncJob.execution_epoch()][lancedb.job.AsyncJob.execution_epoch].
```

#### `Job.export_profile(self, profile_id: str, path: str | os.PathLike[str]) -> None`

```text
Write a retained capture's JSON after successful retrieval.

See [AsyncJob.export_profile][lancedb.job.AsyncJob.export_profile].
```

#### `Job.export_timeline(self, path: str | os.PathLike[str]) -> None`

```text
Write Chrome trace JSON for this Function job.

See :meth:`AsyncJob.export_timeline`. Open the file in Perfetto or
Chrome tracing.

Examples
--------
>>> job.export_timeline("refresh.trace.json")  # doctest: +SKIP
```

#### `Job.failure(self) -> Optional[lancedb._lancedb.JobFailureInfo]`

```text
Return cached failure details without a backend call.

See [AsyncJob.failure()][lancedb.job.AsyncJob.failure].
```

#### `Job.history(self, *, limit: Optional[int] = None, filter: Optional[str] = None) -> Iterator[ForwardRef('pa.Table')]`

```text
Walk retained history in pages. See :meth:`AsyncJob.history`.
```

#### `Job.id(self) -> Optional[str]` (name used in intelkb)

```text
Return the operation's opaque server ID without a backend call.

See [AsyncJob.id()][lancedb.job.AsyncJob.id].
```

#### `Job.job_id(self) -> Optional[str]` (name used in intelkb)

```text
Selected attempt ID; refresh can change it while ``id()`` stays fixed.

Save the value after refreshing for paged diagnostics.
See [AsyncJob.job_id()][lancedb.job.AsyncJob.job_id].
```

#### `Job.job_type(self) -> Optional[str]`

```text
Return the cached job type without a backend call.

See [AsyncJob.job_type()][lancedb.job.AsyncJob.job_type].
```

#### `Job.lifecycle_state(self) -> Optional[lancedb.job.JobState]`

```text
Detailed state last observed.

See [AsyncJob.lifecycle_state()][lancedb.job.AsyncJob.lifecycle_state].
```

#### `Job.operation_id(self) -> Optional[str]`

```text
Root retry identity.

See [AsyncJob.operation_id()][lancedb.job.AsyncJob.operation_id].
```

#### `Job.profile_artifact(self, profile_id: str) -> dict[str, typing.Any]`

```text
Retrieve a completed capture's actual JSON, preserving its format.

See [AsyncJob.profile_artifact][lancedb.job.AsyncJob.profile_artifact].
```

#### `Job.profile_status(self, profile_id: str) -> lancedb.profiling.FunctionProfile`

```text
Fetch capture status, including retained captures after refresh.

See [AsyncJob.profile_status][lancedb.job.AsyncJob.profile_status].
```

#### `Job.progress(self) -> Optional[dict[str, Any]]`

```text
Fetch a structured progress snapshot. See :meth:`AsyncJob.progress`.
```

#### `Job.refresh(self) -> None` (name used in intelkb)

```text
Ask the backend for this job's current state and record.

See :meth:`AsyncJob.refresh`.
```

#### `Job.result(self) -> Optional[Any]` (name used in intelkb)

```text
Return the cached terminal result without a backend call.

See [AsyncJob.result()][lancedb.job.AsyncJob.result].
```

#### `Job.retry(self) -> 'Job[T]'`

```text
Select this attempt's pinned successor. See :meth:`AsyncJob.retry`.
```

#### `Job.retry_of(self) -> Optional[str]`

```text
Immediate predecessor.

See [AsyncJob.retry_of()][lancedb.job.AsyncJob.retry_of].
```

#### `Job.source_table_version(self) -> Optional[int]`

```text
Pinned source snapshot.

See the async handle's
[source_table_version()][lancedb.job.AsyncJob.source_table_version].
```

#### `Job.spec(self) -> Optional[Any]`

```text
Return the complete cached specification without a backend call.

See [AsyncJob.spec()][lancedb.job.AsyncJob.spec].
```

#### `Job.stack(self, worker_id: str) -> dict[str, typing.Any]`

```text
Capture Python thread stacks from a running Function worker.

See [AsyncJob.stack][lancedb.job.AsyncJob.stack] for availability,
permissions and response fields.

Examples
--------
>>> print(job.stack("worker-id")["stacks"])  # doctest: +SKIP
```

#### `Job.state(self) -> Optional[str]` (name used in intelkb)

```text
Return the cached lifecycle state without a backend call.

See [AsyncJob.state()][lancedb.job.AsyncJob.state].
```

#### `Job.stats(self) -> Optional[str]` (name used in intelkb)

```text
Return a printable Function job run report.

See [AsyncJob.stats][lancedb.job.AsyncJob.stats] for metrics and availability.

Examples
--------
>>> print(job.stats())  # doctest: +SKIP
```

#### `Job.status(self) -> str` (name used in intelkb)

```text
Return the current status, usually "running", "finished", "failed",
or "cancelled". A Function refresh waiting for execution workers reports
"waiting_for_capacity".

See :meth:`AsyncJob.status`.
```

#### `Job.status_typed(self) -> lancedb.job.JobState`

```text
Refresh the detailed lifecycle state. See :meth:`AsyncJob.status_typed`.
```

#### `Job.wait(self, timeout: Optional[datetime.timedelta] = None, progress: Any = False) -> ~T` (name used in intelkb)

```text
Block until the operation reaches a terminal state.

Returns the endpoint's typed result, or ``None`` for a unit-result
job.

Raises `JobFailedError` if the operation failed, `JobCancelledError`
if it was cancelled, and `TimeoutError` if `timeout` elapses first.
Transient connection and read errors are retried within that timeout;
if it expires while disconnected, raises `ConnectionError` with
instructions to reconnect. Timing out does not cancel the job.

The timeout error identifies the job and explains that it continues on
the server. Registry jobs include the ``db.open_job(id).wait()``
reattach call; SQL query handles must be kept because their IDs cannot
be reopened through the registry jobs API.

See :meth:`AsyncJob.wait`.
```

#### `Job.wait_for_profile(self, profile_id: str, *, timeout: Optional[datetime.timedelta] = None, poll_interval: Optional[datetime.timedelta] = None) -> lancedb.profiling.FunctionProfile`

```text
Wait for a capture with a configurable timeout and polling cadence.

See [AsyncJob.wait_for_profile][lancedb.job.AsyncJob.wait_for_profile].
A client timeout never cancels the capture or parent refresh job.
```

### `lancedb.functions.FunctionVersion` (class)

Source: `lancedb/functions.py:778`.

Signature: `FunctionVersion(*, name: str, namespace_path: tuple[str, ...] = (), object_id: str, location: str, version: Annotated[str, Strict(strict=True), _PydanticGeneralMetadata(pattern='^[1-9][0-9]*$'), AfterValidator(func=<function _validate_object_version at 0x0000017573BE0EA0>)], image: lancedb.functions.FunctionImage, source_digest: Optional[str] = None, runtime_digest: Optional[str] = None, signature: lancedb.functions.FunctionSignature, secret_bindings: tuple[lancedb.functions.SecretBinding, ...] = (), created_at_millis: int, metadata: collections.abc.Mapping[str, str], disabled: bool, gpu_class: Optional[str] = None, batch_size: Optional[int] = None, max_concurrency: Optional[int] = None, total_cpu_millis: Optional[Annotated[int, Strict(strict=True), Interval(gt=None, ge=1, lt=None, le=18446744073709551615), None]] = None, total_memory_bytes: Optional[Annotated[int, Strict(strict=True), Interval(gt=None, ge=1, lt=None, le=18446744073709551615), None]] = None, total_gpu_count: Optional[Annotated[int, Strict(strict=True), Interval(gt=None, ge=0, lt=None, le=4294967295), None]] = None, row_timeout_seconds: Optional[float] = None, result_stability: Optional[str] = None, runtime: Optional[lancedb.functions.RequestedPythonRuntime] = None, resolved_environment: Optional[lancedb.functions.ResolvedEnvironment] = None, resolved_environments: collections.abc.Mapping[str, lancedb.functions.ResolvedEnvironment] = <factory>) -> None`

```text
A pinned object revision, independent of its executable image digest.

Unknown top-level fields from newer servers are accepted for forward
decoding, but they are not exposed on this value and are omitted from
``to_canonical_json()``. Known fields retain their complete values, while
unknown fields inside the open ``image.descriptor`` mapping remain
available.

``name`` and ``namespace_path`` are the Function's parts, as a
[SecretReference][lancedb.functions.SecretReference] carries a Secret's;
they are what [get_function][lancedb.db.DBConnection.get_function] takes.
An empty ``namespace_path`` is the root namespace.

``source_digest`` identifies the registered source artifact, independently
of the built ``image``. Compare it with
``definition.registration_request.artifact.digest`` to check whether a local
[FunctionDefinition][lancedb.functions.FunctionDefinition] has the same source.
It does not cover dependencies, environment variables, Python version, or
GPU settings. Equal source digests alone do not mean a version can be reused.
It is ``None`` when the server does not provide a source digest.

``runtime_digest`` identifies the declared environment inputs. Compare it
with ``definition.registration_request.runtime.digest`` to check whether
the local runtime matches. It is ``None`` for images built before runtime
identity was exposed. A missing digest cannot establish a match. Reusing a
version also requires matching the source and all other registration inputs,
including signature, Secret bindings, models, and execution controls.

``gpu_class`` records the default GPU pool for this Function version.
Column/MV creation and refresh can override it independently of the
per-worker ``gpu_count`` in the requested runtime.

``batch_size``, ``max_concurrency``, ``row_timeout_seconds``, and
``result_stability`` retain the execution controls reported by the
catalog. They are ``None`` for versions registered before the
corresponding declaration.

``runtime`` contains the requested runtime fields exposed by the SDK.
The canonical runtime identity comes from ``runtime_digest``.
``resolved_environment`` is measured data for a single-platform image:
actual package names and complete versions, optional per-package source,
provenance, and registration warnings. ``resolved_environments`` is the
corresponding map for a multiarchitecture image, keyed by OCI
``os/architecture``. It is never flattened into an aggregate package list.
``None`` or an empty map means the measurement is unknown. ``environment``
is a convenience view with ``requested`` and ``resolved`` members over the
same fields.
```

Public members:


#### `FunctionVersion.__init__(self, /, **data: 'Any') -> 'None'` (name used in intelkb)

```text
Create a new model by parsing and validating input data from keyword arguments.

Raises [`ValidationError`][pydantic_core.ValidationError] if the input data cannot be
validated to form a valid model.

`self` is explicitly positional-only to allow `self` as a field name.
```

#### `FunctionVersion.construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`


#### `FunctionVersion.copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`

```text
Returns a copy of the model.

!!! warning "Deprecated"
    This method is now deprecated; use `model_copy` instead.

If you need `include` or `exclude`, use:

'''python {test="skip" lint="skip"}
data = self.model_dump(include=include, exclude=exclude, round_trip=True)
data = {**data, **(update or {})}
copied = self.model_validate(data)
'''

Args:
    include: Optional set or mapping specifying which fields to include in the copied model.
    exclude: Optional set or mapping specifying which fields to exclude in the copied model.
    update: Optional dictionary of field-value pairs to override field values in the copied model.
    deep: If True, the values of fields that are Pydantic models will be deep-copied.

Returns:
    A copy of the model with included, excluded and updated fields as specified.
```

#### `FunctionVersion.dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`

- `environment` property: Requested and measured environment without adding a second parser.
- `environment_report` property: Per-platform measured reports, keyed by OCI ``os/architecture``.

#### `FunctionVersion.from_json(payload: 'str')`


#### `FunctionVersion.from_orm(obj: 'Any') -> 'Self'`


#### `FunctionVersion.json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'` (name used in intelkb)

- `model_computed_fields` = deprecated_instance_property
- `model_config` = dict

#### `FunctionVersion.model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

```text
Creates a new instance of the `Model` class with validated data.

Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
Default values are respected, but no other validation is performed.

!!! note
    `model_construct()` generally respects the `model_config.extra` setting on the provided model.
    That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
    and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
    Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
    an error if extra values are passed, but they will be ignored.

Args:
    _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
        this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
        Otherwise, the field names from the `values` argument will be used.
    values: Trusted or pre-validated data dictionary.

Returns:
    A new instance of the `Model` class with validated data.
```

#### `FunctionVersion.model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`

```text
!!! abstract "Usage Documentation"
    [`model_copy`](../concepts/models.md#model-copy)

Returns a copy of the model.

!!! note
    The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
    might have unexpected side effects if you store anything in it, on top of the model
    fields (e.g. the value of [cached properties][functools.cached_property]).

Args:
    update: A mapping of values to update the copied model. Updates are *not*
        applied recursively, and no validation is performed on updated values.
        Only the known fields are updated (if unknown keys are being passed and
        the model has [`extra`][pydantic.ConfigDict.extra] set to `'allow'`, they
        are added as extra data).
    deep: Whether a [deep copy][copy.deepcopy] of the model should be performed.

Returns:
    New model instance.
```

#### `FunctionVersion.model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'Dict[str, Any]'`

```text
!!! abstract "Usage Documentation"
    [`model_dump`](../concepts/serialization.md#python-mode)

Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

Args:
    mode: The mode in which `to_python` should run.
        If mode is 'json', the output will only contain JSON serializable types.
        If mode is 'python', the output may contain non-JSON-serializable Python objects.
    include: A set of fields to include in the output.
    exclude: A set of fields to exclude from the output.
    context: Additional context to pass to the serializer.
    by_alias: Whether to use the field's alias in the dictionary key if defined.
    exclude_unset: Whether to exclude fields that have not been explicitly set.
    exclude_defaults: Whether to exclude fields that are set to their default value.
    exclude_none: Whether to exclude fields that have a value of `None`.
    exclude_computed_fields: Whether to exclude computed fields.
        While this can be useful for round-tripping, it is usually recommended to use the dedicated
        `round_trip` parameter instead.
    round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
    warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
        "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
    fallback: A function to call when an unknown value is enco
... (docstring cut; full text in the package source or upstream/)
```

#### `FunctionVersion.model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`

```text
!!! abstract "Usage Documentation"
    [`model_dump_json`](../concepts/serialization.md#json-mode)

Generates a JSON representation of the model using Pydantic's `to_json` method.

Args:
    indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
    ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
        If `False` (the default), these characters will be output as-is.
    include: Field(s) to include in the JSON output.
    exclude: Field(s) to exclude from the JSON output.
    context: Additional context to pass to the serializer.
    by_alias: Whether to serialize using field aliases.
    exclude_unset: Whether to exclude fields that have not been explicitly set.
    exclude_defaults: Whether to exclude fields that are set to their default value.
    exclude_none: Whether to exclude fields that have a value of `None`.
    exclude_computed_fields: Whether to exclude computed fields.
        While this can be useful for round-tripping, it is usually recommended to use the dedicated
        `round_trip` parameter instead.
    round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
    warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
        "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
    fallback: A function to call when an unknown value is encoun
... (docstring cut; full text in the package source or upstream/)
```
- `model_extra` property: Get extra fields set during validation.
- `model_fields` = deprecated_instance_property
- `model_fields_set` property: Returns the set of fields that have been explicitly set on this model instance.

#### `FunctionVersion.model_json_schema(by_alias: 'bool | None' = None, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'Dict[str, Any]'`

```text
Generates a JSON schema for a model class.

Args:
    by_alias: Whether to use field aliases as keys in the generated JSON Schema. If `None` (the default),
        aliases are used unless disabled by the configuration (i.e. `validate_by_alias=False` for validation
        schemas). An explicit value takes precedence over the configuration.
    ref_template: The reference template.
    union_format: The format to use when combining schemas from unions together. Can be one of:

        - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
        keyword to combine schemas (the default).
        - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
        keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
        type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
        `any_of`.
    schema_generator: To override the logic used to generate the JSON schema, as a subclass of
        `GenerateJsonSchema` with your desired modifications
    mode: The mode in which to generate the schema.

Returns:
    The JSON schema for the given model class.
```

#### `FunctionVersion.model_parametrized_name(params: 'tuple[TypeForm[Any], ...]') -> 'str'`

```text
Compute the class name for parametrizations of generic classes.

This method can be overridden to achieve a custom naming scheme for generic BaseModels.

Args:
    params: Tuple of types of the class. Given a generic class
        `Model` with 2 type variables and a concrete model `Model[str, int]`,
        the value `(str, int)` would be passed to `params`.

Returns:
    String representing the new class where `params` are passed to `cls` as type variables.

Raises:
    TypeError: Raised when trying to generate concrete names for non-generic models.
```

#### `FunctionVersion.model_post_init(self, context: 'Any', /) -> 'None'`

```text
Override this method to perform additional initialization after `__init__` and `model_construct`.
This is useful if you want to do some validation that requires the entire model to be initialized.
```

#### `FunctionVersion.model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`

```text
Try to rebuild the pydantic-core schema for the model.

This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
the initial attempt to build the schema, and automatic rebuilding fails.

Args:
    force: Whether to force the rebuilding of the model schema, defaults to `False`.
    raise_errors: Whether to raise errors, defaults to `True`.
    _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
    _types_namespace: The types namespace, defaults to `None`.

Returns:
    Returns `None` if the schema is already "complete" and rebuilding was not required.
    If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.
```

#### `FunctionVersion.model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`

```text
Validate a pydantic model instance.

If validation fails, the resulting [`ValidationError`][pydantic_core.ValidationError] reports the
rejected locations and values. [Logfire](../integrations/logfire.md) can retain the complete validation
input and surrounding trace context for production debugging (see
[Troubleshooting validation errors](../errors/troubleshooting.md)).

Args:
    obj: The object to validate.
    strict: Whether to enforce types strictly.
    extra: Whether to ignore, allow, or forbid extra data during model validation.
        See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
    from_attributes: Whether to extract data from object attributes.
    context: Additional context to pass to the validator.
    by_alias: Whether to use the field's alias when validating against the provided input data.
    by_name: Whether to use the field's name when validating against the provided input data.

Raises:
    ValidationError: If the object could not be validated.

Returns:
    The validated model instance.
```

#### `FunctionVersion.model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`

```text
!!! abstract "Usage Documentation"
    [JSON Parsing](../concepts/json.md#json-parsing)

Validate the given JSON data against the Pydantic model.

A [`ValidationError`][pydantic_core.ValidationError] raised here reports the rejected locations and
values, but may not retain the complete source document. Recording validations with
[Logfire](../integrations/logfire.md) keeps the complete JSON input alongside the error — see
[Troubleshooting validation errors](../errors/troubleshooting.md).

Args:
    json_data: The JSON data to validate.
    strict: Whether to enforce types strictly.
    extra: Whether to ignore, allow, or forbid extra data during model validation.
        See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
    context: Extra variables to pass to the validator.
    by_alias: Whether to use the field's alias when validating against the provided input data.
    by_name: Whether to use the field's name when validating against the provided input data.

Returns:
    The validated Pydantic model.

Raises:
    ValidationError: If `json_data` is not a JSON string or the object could not be validated.
```

#### `FunctionVersion.model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`

```text
Validate the given object with string data against the Pydantic model.

Args:
    obj: The object containing string data to validate.
    strict: Whether to enforce types strictly.
    extra: Whether to ignore, allow, or forbid extra data during model validation.
        See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
    context: Extra variables to pass to the validator.
    by_alias: Whether to use the field's alias when validating against the provided input data.
    by_name: Whether to use the field's name when validating against the provided input data.

Returns:
    The validated Pydantic model.
```

#### `FunctionVersion.parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'` (name used in intelkb)


#### `FunctionVersion.parse_obj(obj: 'Any') -> 'Self'`


#### `FunctionVersion.parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`


#### `FunctionVersion.schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'` (name used in intelkb)


#### `FunctionVersion.schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`


#### `FunctionVersion.to_canonical_json(self) -> 'str'`


#### `FunctionVersion.update_forward_refs(**localns: 'Any') -> 'None'`


#### `FunctionVersion.validate(value: 'Any') -> 'Self'` (name used in intelkb)


### `lancedb.secrets.SecretInfo` (class)

Source: `lancedb/secrets.py:164`.

Signature: `SecretInfo(name: 'str', created_at_millis: 'int', updated_at_millis: 'int')`

```text
What a database records about a Secret. Never its value.

Returned by
[DBConnection.describe_secret][lancedb.db.DBConnection.describe_secret].
```

Public members:


#### `SecretInfo.__init__(self, name: 'str', created_at_millis: 'int', updated_at_millis: 'int')` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```
- `created_at_millis` property: When the Secret was created, in milliseconds since the Unix epoch.

#### `SecretInfo.from_json(value: 'dict') -> "'SecretInfo'"`

- `name` property (name used in intelkb): The Secret's database-scoped name.
- `updated_at_millis` property: When the Secret's value was last rotated, in epoch milliseconds.

### `lancedb.view.ViewDescription` (class)

Source: `lancedb/view.py:20`.

Signature: `ViewDescription(name: 'str', query: 'str', default_database: 'str', schema: "'pa.Schema'", namespace_path: 'List[str]' = <factory>, default_namespace_path: 'List[str]' = <factory>) -> None`

```text
What a database records about one view.
```

Public members:


#### `ViewDescription.__init__(self, name: 'str', query: 'str', default_database: 'str', schema: "'pa.Schema'", namespace_path: 'List[str]' = <factory>, default_namespace_path: 'List[str]' = <factory>) -> None` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

### `lancedb.graph.PropertyGraph` (class)

Source: `lancedb/graph.py:231`.

Signature: `PropertyGraph(graph: 'AsyncPropertyGraph')`

```text
Synchronous variant of
[AsyncPropertyGraph][lancedb.graph.AsyncPropertyGraph].
```

Public members:


#### `PropertyGraph.__init__(self, graph: 'AsyncPropertyGraph')` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `PropertyGraph.describe(self) -> 'PropertyGraphDescription'` (name used in intelkb)

```text
The graph's node and edge tables, each with the properties create
resolved.
```
- `name` property (name used in intelkb): The graph's name within its namespace.
- `namespace_path` property: The namespace holding the graph; empty is the root namespace.

### `lancedb.server_info.ServerInfo` (class)

Source: `lancedb/server_info.py:17`.

Signature: `ServerInfo(...)`

```text
The responding query node and its configured Function runtime.

``query_node`` can be ``None`` when the executable has no build metadata.
``build_date`` is a UTC RFC 3339 timestamp when known. During a rolling
upgrade, separate requests can reach different query-node builds.
Configured images do not establish the version of a running job.
```

Public members:


#### `ServerInfo.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `ServerInfo.clear(...)` (name used in intelkb)

```text
D.clear() -> None.  Remove all items from D.
```

#### `ServerInfo.copy(...)`

```text
D.copy() -> a shallow copy of D
```

#### `ServerInfo.fromkeys(iterable, value=None, /)` (name used in intelkb)

```text
Create a new dictionary with keys from iterable and values set to value.
```

#### `ServerInfo.get(self, key, default=None, /)` (name used in intelkb)

```text
Return the value for key if key is in the dictionary, else default.
```

#### `ServerInfo.items(...)` (name used in intelkb)

```text
D.items() -> a set-like object providing a view on D's items
```

#### `ServerInfo.keys(...)` (name used in intelkb)

```text
D.keys() -> a set-like object providing a view on D's keys
```

#### `ServerInfo.pop(key, default=<unrepresentable>, /)` (name used in intelkb)

```text
D.pop(k[,d]) -> v, remove specified key and return the corresponding value.

If the key is not found, return the default if given; otherwise,
raise a KeyError.
```

#### `ServerInfo.popitem(self, /)`

```text
Remove and return a (key, value) pair as a 2-tuple.

Pairs are returned in LIFO (last-in, first-out) order.
Raises KeyError if the dict is empty.
```

#### `ServerInfo.setdefault(self, key, default=None, /)` (name used in intelkb)

```text
Insert key with a value of default if key is not in the dictionary.

Return the value for key if key is in the dictionary, else default.
```

#### `ServerInfo.update(...)` (name used in intelkb)

```text
D.update([E, ]**F) -> None.  Update D from mapping/iterable E and F.
If E is present and has a .keys() method, then does:  for k in E.keys(): D[k] = E[k]
If E is present and lacks a .keys() method, then does:  for k, v in E: D[k] = v
In either case, this is followed by: for k in F:  D[k] = F[k]
```

#### `ServerInfo.values(...)` (name used in intelkb)

```text
D.values() -> an object providing a view on D's values
```

### `lancedb.sql.Query` (class)

Source: `lancedb/sql.py:139`.

Signature: `Query(inner: lancedb.sql.AsyncQuery)`

```text
Synchronous counterpart of :class:`AsyncQuery`.
```

Public members:


#### `Query.__init__(self, inner: lancedb.sql.AsyncQuery)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `Query.cancel(self) -> None`

```text
Request cancellation of this query's Flight execution.

A durable server-side job may reject this operation because its Flight
waiter cannot cancel the registry job. Use ``connection.cancel_job()``
with ``job_id`` to cancel that job.
```

#### `Query.describe(self) -> QueryDescription` (name used in intelkb)

```text
Get a point-in-time description of the query.
```
- `id` property (name used in intelkb): The stable identifier scoped to the connection that submitted it.
- `job_id` property (name used in intelkb): The durable Job Registry id once the server reports this query as a job.

#### `Query.reader(self) -> pyarrow.lib.RecordBatchReader` (name used in intelkb)

```text
Wait for the initial result stream and return a blocking reader.

Results are single-consumer. Calling this method more than once on the
same query raises an error. Later batches block only until they become
available, without waiting for the full query to finish.
```

### `lancedb.table.TableDelta` (class)

Source: `lancedb/table.py:10812`.

Signature: `TableDelta(inner: 'Any')`

```text
Streaming row changes between two table versions.

Created by [Table.delta][lancedb.table.Table.delta]. The endpoints are
fixed when the delta is created.

Row-level readers require stable row ids at both endpoints. Create the
table with ``storage_options={"new_table_enable_stable_row_ids": "true"}``
to enable them. [list_transactions][lancedb.table.TableDelta.list_transactions]
works without stable row ids.

A nonempty range that contains a ``Restore``, or whose transaction history
is incomplete, rejects the row-level readers. Recompute the checkpoint with
a full rescan and reinitialize it at the end version; transaction history
remains available.
```

Public members:


#### `TableDelta.__init__(self, inner: 'Any')` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```
- `begin_version` property: The version this delta starts from (exclusive).

#### `TableDelta.deleted_row_ids(self) -> 'pa.RecordBatchReader'`

```text
Stream the ``_rowid`` values of rows deleted in the range.

Each batch carries one ``_rowid`` column of type ``uint64``. Deleted
rows are not reconstructed from earlier versions.
```
- `end_version` property: The version this delta ends at (inclusive).

#### `TableDelta.inserted_rows(self) -> 'pa.RecordBatchReader'`

```text
Stream rows inserted in ``(begin_version, end_version]``.

Each batch carries the table columns plus ``_rowid``,
``_row_created_at_version``, and ``_row_last_updated_at_version``.
```

#### `TableDelta.list_transactions(self) -> 'List[Dict[str, Any]]'`

```text
List transactions committed in ``(begin_version, end_version]``.

Each item has ``read_version``, ``uuid``, ``operation``, ``tag``, and
``transaction_properties``. Unlike row readers, this works without
stable row ids.
```

#### `TableDelta.updated_rows(self) -> 'pa.RecordBatchReader'`

```text
Stream rows updated in ``(begin_version, end_version]``.

Newly inserted rows are excluded; use
[upserted_rows][lancedb.table.TableDelta.upserted_rows] for both.
```

#### `TableDelta.upserted_rows(self) -> 'pa.RecordBatchReader'`

```text
Stream inserted and updated rows in ``(begin_version, end_version]``.
```

### `lancedb.prewarm.PrewarmDataPlan` (class)

Source: `lancedb/prewarm.py:51`.

Signature: `PrewarmDataPlan(table_version: int, plan: str, pruning: lancedb.prewarm.PrewarmPruningSummary) -> None`

```text
Metadata-only preview for a snapshot, without a warming job.

A later submission chooses its own snapshot and can produce a different
plan. ``plan`` is readable display text; use ``pruning`` for structured facts.
```

Public members:


#### `PrewarmDataPlan.__init__(self, table_version: int, plan: str, pruning: lancedb.prewarm.PrewarmPruningSummary) -> None` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `PrewarmDataPlan.from_json(raw: str) -> 'PrewarmDataPlan'`


### `lancedb.prewarm.PrewarmDataResult` (class)

Source: `lancedb/prewarm.py:11`.

Signature: `PrewarmDataResult(table_version: int, executors_targeted: Optional[int] = None, executors_completed: Optional[int] = None, executors_partial: Optional[int] = None, fragments_selected: Optional[int] = None, ranges_completed: Optional[int] = None, bytes_read: Optional[int] = None) -> None`

```text
Reported executor work for a pinned snapshot, not guaranteed cache residency.

Counts omitted by older workers remain None. I/O counts are unknown when
executors do not report them. Partial completions are a subset of completed
executors and may reflect cache pressure.
```

Public members:


#### `PrewarmDataResult.__init__(self, table_version: int, executors_targeted: Optional[int] = None, executors_completed: Optional[int] = None, executors_partial: Optional[int] = None, fragments_selected: Optional[int] = None, ranges_completed: Optional[int] = None, bytes_read: Optional[int] = None) -> None` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```
- `bytes_read` = NoneType
- `executors_completed` = NoneType
- `executors_partial` = NoneType
- `executors_targeted` = NoneType
- `fragments_selected` = NoneType

#### `PrewarmDataResult.from_json(raw: str) -> 'PrewarmDataResult'`

- `ranges_completed` = NoneType

### `lancedb.table.TableStatistics` (class)

Source: `lancedb/table.py:10547`.

Signature: `TableStatistics(total_bytes: 'int', num_rows: 'int', num_deleted_rows: 'Optional[int]', num_indices: 'int', fragment_stats: 'FragmentStatistics') -> None`

```text
Statistics about a table and fragments.

Attributes
----------
total_bytes: int
    The total size, in bytes, of the table's data files, index files, and
    overlay files. Read from the manifest, so this excludes deletion files
    and manifests.
num_rows: int
    The total number of rows in the table.
num_deleted_rows: Optional[int]
    The total number of rows marked as deleted across all fragments of the
    table. These rows are not counted in ``num_rows``, but still occupy space
    on disk until the table is compacted, so a large value here indicates
    that the table should be optimized. Fragments in which every row was
    deleted are dropped outright, so their rows are not counted here.
    ``None`` when the backend does not report deletion counts.
num_indices: int
    The total number of indices in the table.
fragment_stats: FragmentStatistics
    Statistics about fragments in the table.
```

Public members:


#### `TableStatistics.__init__(self, total_bytes: 'int', num_rows: 'int', num_deleted_rows: 'Optional[int]', num_indices: 'int', fragment_stats: 'FragmentStatistics') -> None` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

### `lancedb.merge.LanceMergeInsertBuilder` (class)

Source: `lancedb/merge.py:19`.

Signature: `LanceMergeInsertBuilder(table: "'Table'", on: 'List[str]')`

```text
Builder for a LanceDB merge insert operation

See [`merge_insert`][lancedb.table.Table.merge_insert] for
more context
```

Public members:


#### `LanceMergeInsertBuilder.__init__(self, table: "'Table'", on: 'List[str]')` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `LanceMergeInsertBuilder.execute(self, new_data: 'DATA', on_bad_vectors: 'str' = 'error', fill_value: 'float' = 0.0, timeout: 'Optional[timedelta]' = None, *, retries: 'Optional[int]' = None) -> 'MergeInsertResult'` (name used in intelkb)

```text
Executes the merge insert operation

Nothing is returned but the [`Table`][lancedb.table.Table] is updated

Parameters
----------
new_data: DATA
    New records which will be matched against the existing records
    to potentially insert or update into the table.  This parameter
    can be anything you use for [`add`][lancedb.table.Table.add]
on_bad_vectors: str, default "error"
    What to do if any of the vectors are not the same size or contains NaNs.
    One of "error", "drop", "fill".
fill_value: float, default 0.
    The value to use when filling vectors. Only used if on_bad_vectors="fill".
timeout: Optional[timedelta], default None
    Maximum time to run the operation before cancelling it.

    By default, there is a 30-second timeout that is only enforced after the
    first attempt. This is to prevent spending too long retrying to resolve
    conflicts. For example, if a write attempt takes 20 seconds and fails,
    the second attempt will be cancelled after 10 seconds, hitting the
    30-second timeout. However, a write that takes one hour and succeeds on the
    first attempt will not be cancelled.

    When this is set, the timeout is enforced on all attempts, including
    the first. For remote tables it is sent as a server execution timeout;
    it does not extend HTTP read or proxy idle timeouts, or prove that a
    failed request did not commit.
retries: int, optional
    Override the remote retry budget for this execution only (0 to 255).
    Use ``execute(n
... (docstring cut; full text in the package source or upstream/)
```

#### `LanceMergeInsertBuilder.use_index(self, use_index: 'bool') -> 'LanceMergeInsertBuilder'`

```text
Controls whether to use indexes for the merge operation.

When set to `True` (the default), the operation will use an index if available
on the join key for improved performance. When set to `False`, it forces a full
table scan even if an index exists. This can be useful for benchmarking or when
the query optimizer chooses a suboptimal path.

Parameters
----------
use_index: bool
    Whether to use indices for the merge operation. Defaults to `True`.
```

#### `LanceMergeInsertBuilder.use_rte(self, enable: 'bool') -> 'LanceMergeInsertBuilder'`

```text
Control RTE routing for this merge.

By default (unset), a `merge_insert` on a table with an RTE write spec is
routed through Lance's MemWAL shard writer, and a table without one uses
the standard path.

Parameters
----------
enable: bool
    ``True`` forces RTE routing and errors if the table has no RTE
    write spec. ``False`` forces the standard write path even when a spec
    is set.
```

#### `LanceMergeInsertBuilder.validate_single_shard(self, validate_single_shard: 'bool') -> 'LanceMergeInsertBuilder'`

```text
Controls how an LSM merge checks that its input targets a single shard.

When a table has an RTE write spec, every row in a `merge_insert` call
must route to the same shard. When `True` (the default), every row is
inspected to verify this. When `False`, only the first row is inspected
and the shard it routes to is used for the whole input — a faster path
for callers that have already pre-sharded their input.

Has no effect on tables without an RTE write spec.

Parameters
----------
validate_single_shard: bool
    Whether to check every row routes to one shard. Defaults to `True`.
```

#### `LanceMergeInsertBuilder.when_matched_update_all(self, *, where: 'Optional[str]' = None) -> 'LanceMergeInsertBuilder'`

```text
Rows that exist in both the source table (new data) and
the target table (old data) will be updated, replacing
the old row with the corresponding matching row.

If there are multiple matches then the behavior is undefined.
Currently this causes multiple copies of the row to be created
but that behavior is subject to change.

Parameters
----------
where: Optional[str], default None
    An optional filter to limit which rows are updated. Column
    references in this expression must be prefixed with "target."
    to refer to the existing table data. For example, to only
    update rows where the existing color is red, use:
    ``where="target.color = 'red'"``
```

#### `LanceMergeInsertBuilder.when_not_matched_by_source_delete(self, condition: 'Union[str, Expr, None]' = None) -> 'LanceMergeInsertBuilder'`

```text
Rows that exist only in the target table (old data) will be
deleted.  An optional condition can be provided to limit what
data is deleted.

Parameters
----------
condition: str or :class:`~lancedb.expr.Expr` or None, default None
    If None then all such rows will be deleted.  Otherwise the
    condition will be used as a filter to limit what rows are deleted.
    Can be a SQL string or a type-safe :class:`~lancedb.expr.Expr`
    built with :func:`~lancedb.expr.col` and :func:`~lancedb.expr.lit`.
```

#### `LanceMergeInsertBuilder.when_not_matched_insert_all(self) -> 'LanceMergeInsertBuilder'`

```text
Rows that exist only in the source table (new data) should
be inserted into the target table.
```

### `lancedb.query.LanceQueryBuilder` (class)

Source: `lancedb/query.py:1266`.

Signature: `LanceQueryBuilder(table: "'Table'")`

```text
An abstract query builder. Subclasses are defined for vector search,
full text search, hybrid, and plain SQL filtering.
```

Public members:


#### `LanceQueryBuilder.__init__(self, table: "'Table'")` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `LanceQueryBuilder.analyze_plan(self, distributed_metrics: 'AnalyzePlanDistributedMetrics' = 'aggregate') -> 'str'`

```text
Run the query and return its execution plan with runtime metrics.

This returns detailed metrics for each step, such as elapsed time,
rows processed, bytes read, and I/O stats. It is useful for debugging
and performance tuning.

Examples
--------
>>> import lancedb
>>> db = lancedb.connect("./.lancedb")
>>> table = db.create_table("my_table", [{"vector": [99.0, 99]}])
>>> query = [100, 100]
>>> plan = table.search(query).analyze_plan()
>>> print(plan)  # doctest: +ELLIPSIS, +NORMALIZE_WHITESPACE
AnalyzeExec verbose=true, elapsed=..., metrics=...
  TracedExec, elapsed=..., metrics=...
    ProjectionExec: elapsed=..., expr=[...],
    metrics=[output_rows=..., elapsed_compute=..., output_bytes=...]
      GlobalLimitExec: elapsed=..., skip=0, fetch=10,
      metrics=[output_rows=..., elapsed_compute=..., output_bytes=...]
        FilterExec: elapsed=..., _distance@2 IS NOT NULL, metrics=[...]
          SortExec: elapsed=..., TopK(fetch=1), expr=[...],
          preserve_partitioning=[...], filter=[...],
          metrics=[output_rows=..., elapsed_compute=...,
          output_bytes=..., row_replacements=...]
            KNNVectorDistance: elapsed=..., metric=l2,
            metrics=[output_rows=..., elapsed_compute=...,
            output_bytes=..., output_batches=...]
              LanceRead: elapsed=..., uri=..., projection=[vector],
              num_fragments=..., range_before=None, range_after=None,
              row_id=true, row_addr=false,
              full_filter=--, ref
... (docstring cut; full text in the package source or upstream/)
```

#### `LanceQueryBuilder.create(table: "'Table'", query: "Optional[Union[np.ndarray, str, 'PIL.Image.Image', Tuple]]", query_type: 'str', vector_column_name: 'str', ordering_field_name: 'Optional[str]' = None, fts_columns: 'Optional[Union[str, List[str]]]' = None, fast_search: 'bool' = None, operator: "Optional[Union[FullTextOperator, Literal['AND', 'OR']]]" = None) -> 'Self'`

```text
Create a query builder based on the given query and query type.

Parameters
----------
table: Table
    The table to query.
query: Optional[Union[np.ndarray, str, "PIL.Image.Image", Tuple]]
    The query to use. If None, an empty query builder is returned
    which performs simple SQL filtering.
query_type: str
    The type of query to perform. One of "vector", "fts", "hybrid", or "auto".
    If "auto", the query type is inferred based on the query.
vector_column_name: str
    The name of the vector column to use for vector search.
ordering_field_name: Optional[str]
    .. deprecated:: 0.27.0
        Use ``order_by()`` method instead.
fts_columns: Optional[Union[str, List[str]]]
    The columns to search in for full text search.
fast_search: bool
    Skip flat search of unindexed data.
```

#### `LanceQueryBuilder.explain_plan(self, verbose: 'Optional[bool]' = False) -> 'str'`

```text
Return the execution plan for this query.

Examples
--------
>>> import lancedb
>>> db = lancedb.connect("./.lancedb")
>>> table = db.create_table("my_table", [{"vector": [99.0, 99]}])
>>> query = [100, 100]
>>> plan = table.search(query).explain_plan(True)
>>> print(plan) # doctest: +ELLIPSIS, +NORMALIZE_WHITESPACE
ProjectionExec: expr=[vector@0 as vector, _distance@2 as _distance]
  GlobalLimitExec: skip=0, fetch=10
    FilterExec: _distance@2 IS NOT NULL
      SortExec: TopK(fetch=1), expr=[_distance@2 ASC NULLS LAST, _rowid@1 ASC NULLS LAST], preserve_partitioning=[false]
        KNNVectorDistance: metric=l2
          LanceRead: uri=..., projection=[vector], num_fragments=..., ...
<BLANKLINE>

Parameters
----------
verbose : bool, default False
    Use a verbose output format.

Returns
-------
plan : str
```

#### `LanceQueryBuilder.fragment_ids(self, fragment_ids: 'List[int]') -> 'Self'`

```text
Restrict an embedded plain-scan blob query to the given fragment ids.

Fragment selection uses the same supported ``to_pandas()`` path as
``with_fragments()``. On that path, an empty list selects no rows and
missing ids raise ``ValueError``. Other terminals and remote tables
raise ``NotImplementedError`` before scanning instead of silently
scanning the full table. Blob-specific ``to_pandas()`` fallbacks keep
their existing validation errors.

Parameters
----------
fragment_ids : list[int]
    Fragment ids from ``table.to_lance().get_fragments()``.

Returns
-------
LanceQueryBuilder
    The LanceQueryBuilder object.
```

#### `LanceQueryBuilder.limit(self, limit: 'Union[int, None]') -> 'Self'` (name used in intelkb)

```text
Set the maximum number of results to return.

Parameters
----------
limit: int
    The maximum number of results to return.
    The default query limit is 10 results.
    For ANN/KNN queries, you must specify a limit.
    For plain searches, all records are returned if limit not set.
    *WARNING* if you have a large dataset, setting
    the limit to a large number, e.g. the table size,
    can potentially result in reading a
    large amount of data into memory and cause
    out of memory issues.

Returns
-------
LanceQueryBuilder
    The LanceQueryBuilder object.
```

#### `LanceQueryBuilder.offset(self, offset: 'int') -> 'Self'`

```text
Set the offset for the results.

Parameters
----------
offset: int
    The offset to start fetching results from.

Returns
-------
LanceQueryBuilder
    The LanceQueryBuilder object.
```

#### `LanceQueryBuilder.order_by(self, ordering: '_OrderingInput' = None) -> 'Self'`

```text
Set the ordering for the results.

Parameters
----------
ordering: Optional[Union[str, tuple, ColumnOrdering, dict, list]]
    The ordering to use for the results. Each entry can be a column
    name, a ``(column_name, "asc"|"desc")`` tuple, a
    [ColumnOrdering][lancedb.query.ColumnOrdering], or a dict with a
    ``column_name`` key. A bare tuple is a single direction pair, while
    a list contains separate orderings, so ``("a", "desc")`` sorts by
    ``a`` descending and ``["a", "desc"]`` sorts by both columns.
    Pass ``None`` or an empty list to clear the ordering.

Returns
-------
LanceQueryBuilder
    The LanceQueryBuilder object.

Examples
--------
>>> import lancedb
>>> db = lancedb.connect("memory://")
>>> table = db.create_table("ordering", [{"name": "b"}, {"name": "a"}])
>>> table.search().order_by(["name"]).to_list()
[{'name': 'a'}, {'name': 'b'}]
>>> table.search().order_by([("name", "desc")]).to_list()
[{'name': 'b'}, {'name': 'a'}]
```

#### `LanceQueryBuilder.rerank(self, reranker: 'Reranker') -> 'Self'`

```text
Rerank the results using the specified reranker.

Parameters
----------
reranker: Reranker
    The reranker to use.

Returns
-------

The LanceQueryBuilder object.
```

#### `LanceQueryBuilder.select(self, columns: 'Union[list[str], dict[str, Union[str, Expr]]]') -> 'Self'` (name used in intelkb)

```text
Set the columns to return.

Parameters
----------
columns: list of str, or dict of str to str or Expr
    List of column names to be fetched.
    Or a dictionary of column names to SQL expressions or
    :class:`~lancedb.expr.Expr` objects.
    All columns are fetched if None or unspecified.

Returns
-------
LanceQueryBuilder
    The LanceQueryBuilder object.
```

#### `LanceQueryBuilder.text(self, text: 'str | FullTextQuery') -> 'Self'` (name used in intelkb)

```text
Set the text to search for.

Parameters
----------
text: str | FullTextQuery
    If a string, it is treated as a MatchQuery.
    If a FullTextQuery object, it is used directly.

Returns
-------
LanceQueryBuilder
    The LanceQueryBuilder object.
```

#### `LanceQueryBuilder.to_arrow(self, *, timeout: 'Optional[timedelta]' = None, blob_mode: 'BlobMode' = 'lazy') -> 'pa.Table'` (name used in intelkb)

```text
Execute the query and return the results as an
[Apache Arrow Table](https://arrow.apache.org/docs/python/generated/pyarrow.Table.html#pyarrow.Table).

In addition to the selected columns, LanceDB also returns a vector
and also the "_distance" column which is the distance between the query
vector and the returned vectors.

This collects all results in memory. To process a large result a batch
at a time, use [to_batches][lancedb.query.LanceQueryBuilder.to_batches].

Parameters
----------
timeout: Optional[timedelta]
    The maximum time to wait for the query to complete.
    If None, wait indefinitely.
blob_mode: str, default "lazy"
    ``"lazy"`` returns blob v2 descriptors that carry the row id
    ``fetch_blobs`` reads. ``"descriptions"`` returns them without it.
    ``"bytes"`` returns payload bytes for supported row-addressable blob
    columns and raises for blobs inside lists.
```

#### `LanceQueryBuilder.to_batches(self, /, batch_size: 'Optional[int]' = None, *, timeout: 'Optional[timedelta]' = None, blob_mode: 'BlobMode' = 'lazy') -> 'pa.RecordBatchReader'`

```text
Execute the query and return the results as a pyarrow
[RecordBatchReader](https://arrow.apache.org/docs/python/generated/pyarrow.RecordBatchReader.html)

For blob v2 projections, the default ``blob_mode="lazy"`` keeps the
auto ``_rowid`` column visible so batch consumers can call
``fetch_blobs``. The ``"bytes"`` and ``"descriptions"`` modes hide
automatic row ids.

A remote table decodes batches as they arrive when the server streams
query results. If the response stops partway, reading raises
[ResponseInterruptedError][lancedb.remote.errors.ResponseInterruptedError]
after the batches already returned, which are valid but incomplete.

Parameters
----------
batch_size: int
    The maximum number of selected records in a RecordBatch object.
timeout: Optional[timedelta]
    The maximum time to wait for the query to complete.
    If None, wait indefinitely.
    The timeout also covers reading the batches, so consuming them
    slowly can exceed it.
blob_mode: str, default "lazy"
    ``"lazy"`` keeps blob v2 descriptors and auto row ids for manual
    fetches. ``"descriptions"`` omits auto row ids. ``"bytes"`` fetches
    supported row-addressable blob payloads one batch at a time, without
    requiring pylance. Bytes mode has the same restrictions as
    :meth:`to_arrow`.

Examples
--------
Stream blob payloads with ``query.to_batches(blob_mode="bytes")`` and
convert each batch separately with ``batch.to_pandas()``.
```

#### `LanceQueryBuilder.to_df(self) -> "'pd.DataFrame'"`

```text
*Deprecated alias for `to_pandas()`. Please use `to_pandas()` instead.*

Execute the query and return the results as a pandas DataFrame.
In addition to the selected columns, LanceDB also returns a vector
and also the "_distance" column which is the distance between the query
vector and the returned vector.


.. deprecated:: 0.3.1
   This will be removed in 0.4.0. Use to_pandas() instead
```

#### `LanceQueryBuilder.to_list(self, *, timeout: 'Optional[timedelta]' = None, blob_mode: 'BlobMode' = 'lazy') -> 'List[dict]'` (name used in intelkb)

```text
Execute the query and return the results as a list of dictionaries.

Each list entry is a dictionary with the selected column names as keys,
or all table columns if `select` is not called. The vector and the "_distance"
fields are returned whether or not they're explicitly selected.

Parameters
----------
timeout: Optional[timedelta]
    The maximum time to wait for the query to complete.
    If None, wait indefinitely.
blob_mode: str, default "lazy"
    Passed through to :meth:`to_arrow`.
```

#### `LanceQueryBuilder.to_pandas(self, flatten: 'Optional[Union[int, bool]]' = None, *, blob_mode: 'BlobMode' = 'lazy', timeout: 'Optional[timedelta]' = None, **kwargs) -> "'pd.DataFrame'"`

```text
Execute the query and return the results as a pandas DataFrame.
In addition to the selected columns, LanceDB also returns a vector
and also the "_distance" column which is the distance between the query
vector and the returned vector.

Parameters
----------
flatten: Optional[Union[int, bool]]
    If flatten is True, flatten all nested columns.
    If flatten is an integer, flatten the nested columns up to the
    specified depth.
    If unspecified, do not flatten the nested columns.
timeout: Optional[timedelta]
    The maximum time to wait for the query to complete.
    If None, wait indefinitely.
blob_mode: str, default "lazy"
    Controls how blob columns are returned. Local blob v2 queries support
    ``"bytes"`` and ``"descriptions"`` without pylance. Eligible local
    plain scans also support ``"bytes"`` for row-addressable legacy blob
    columns without pylance. Other local blob v2 queries return
    descriptors in ``"lazy"`` and ``"descriptions"`` modes, or payloads
    in ``"bytes"`` mode, through :meth:`to_arrow`.
    Enterprise queries support ``"bytes"`` at the query response's
    snapshot and ``"descriptions"`` without payload reads. Remote
    ``"lazy"`` handles are not supported.
**kwargs
    Forwarded to pyarrow.Table.to_pandas after query execution and
    optional flattening.
```

#### `LanceQueryBuilder.to_polars(self, *, timeout: 'Optional[timedelta]' = None) -> "'pl.DataFrame'"`

```text
Execute the query and return the results as a Polars DataFrame.
In addition to the selected columns, LanceDB also returns a vector
and also the "_distance" column which is the distance between the query
vector and the returned vector.

Parameters
----------
timeout: Optional[timedelta]
    The maximum time to wait for the query to complete.
    If None, wait indefinitely.
```

#### `LanceQueryBuilder.to_pydantic(self, model: 'type[T]', *, timeout: 'Optional[timedelta]' = None) -> 'list[T]'`

```text
Return the table as a list of pydantic models.

Parameters
----------
model: Type[LanceModel]
    The pydantic model to use.
timeout: Optional[timedelta]
    The maximum time to wait for the query to complete.
    If None, wait indefinitely.

Returns
-------
List[LanceModel]
```

#### `LanceQueryBuilder.to_query_object(self) -> 'Query'`

```text
Return a serializable representation of the query

Returns
-------
Query
    The serializable representation of the query
```

#### `LanceQueryBuilder.use_rte(self, enable: 'bool') -> 'Self'`

```text
Control RTE LSM read routing for this query.

By default (unset), a query against a table with an RTE write spec is
routed through the LSM scanner so it also returns data written via the
``merge_insert`` LSM path that has not yet been compacted into the base
table (active/frozen memtables + SSTables); a table without a
spec reads the base table.

Parameters
----------
enable : bool
    ``True`` forces the LSM scanner and errors if the table has no RTE
    write spec. ``False`` bypasses the RTE and reads the base table
    only, even when a spec is present.

Returns
-------
LanceQueryBuilder
    The LanceQueryBuilder object.
```

#### `LanceQueryBuilder.vector(self, vector: 'Union[VEC, Tuple]') -> 'Self'` (name used in intelkb)

```text
Set the vector to search for.

Parameters
----------
vector: list, tuple, np.ndarray, pa.Array, or pa.ChunkedArray
    The vector to search for.

Returns
-------
LanceQueryBuilder
    The LanceQueryBuilder object.
```

#### `LanceQueryBuilder.where(self, where: 'Union[str, Expr]', prefilter: 'bool' = True) -> 'Self'` (name used in intelkb)

```text
Set the where clause.

Parameters
----------
where: str or :class:`~lancedb.expr.Expr`
    The filter condition.  Can be a SQL string or a type-safe
    :class:`~lancedb.expr.Expr` built with :func:`~lancedb.expr.col`
    and :func:`~lancedb.expr.lit`.
prefilter: bool, default True
    If True, apply the filter before vector search, otherwise the
    filter is applied on the result of vector search.
    This feature is **EXPERIMENTAL** and may be removed and modified
    without warning in the future.

Returns
-------
LanceQueryBuilder
    The LanceQueryBuilder object.

Notes
-----
Calling this multiple times combines the filters with a logical AND
rather than replacing the previous filter.

Spatial predicates such as ``ST_Intersects(geom, ST_GeomFromText(...))``
work on GeoArrow columns and use an [RTree][lancedb.index.RTree] index
when one exists.
```

#### `LanceQueryBuilder.with_fragments(self, fragments: 'Any') -> 'Self'`

```text
Restrict an embedded plain-scan blob query to the given Lance fragments.

Fragment selection is supported only when ``to_pandas()`` uses the
embedded Lance plain-scan path: the table is an embedded, non-memory
Lance dataset, the query is a plain scan (no vector, full-text, take,
postfilter, or ordering), and the selected output includes a blob
column. Other terminals and remote tables raise ``NotImplementedError``
before scanning instead of silently scanning the full table.
Blob-specific ``to_pandas()`` fallbacks keep their existing validation
errors.

Parameters
----------
fragments : list[lance.Fragment]
    Fragments from ``table.to_lance().get_fragments()``. Pass fragments
    from the same dataset snapshot. Use ``fragment_ids()`` instead when
    ``scan_in_order(True)`` is set; fragment objects cannot be validated
    against the pinned dataset version.

Returns
-------
LanceQueryBuilder
    The LanceQueryBuilder object.
```

#### `LanceQueryBuilder.with_row_address(self, with_row_address: 'bool' = True) -> 'Self'`

```text
Set whether to return row addresses.

Parameters
----------
with_row_address: bool, default True
    If True, return the _rowaddr column in the results.

Returns
-------
LanceQueryBuilder
    The LanceQueryBuilder object.
```

#### `LanceQueryBuilder.with_row_id(self, with_row_id: 'bool') -> 'Self'`

```text
Set whether to return row ids.

Parameters
----------
with_row_id: bool
    If True, return _rowid column in the results.

Returns
-------
LanceQueryBuilder
    The LanceQueryBuilder object.
```

### `lancedb.query.LanceTakeQueryBuilder` (class)

Source: `lancedb/query.py:6347`.

Signature: `LanceTakeQueryBuilder(inner: 'AsyncTakeQuery')`

```text
Builder for parameterizing and executing take queries.
```

Public members:


#### `LanceTakeQueryBuilder.__init__(self, inner: 'AsyncTakeQuery')` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `LanceTakeQueryBuilder.analyze_plan(self, distributed_metrics: 'AnalyzePlanDistributedMetrics' = 'aggregate') -> 'str'`

```text
Execute the query and display with runtime metrics.

Parameters
----------
distributed_metrics : Literal["aggregate", "per_worker", "full"]
    Defaults to "aggregate".
    How distributed worker metrics are displayed for remote query plans.

Returns
-------
plan : str
```

#### `LanceTakeQueryBuilder.explain_plan(self, verbose: 'Optional[bool]' = False)`

```text
Return the execution plan for this query.

Examples
--------
>>> import asyncio
>>> from lancedb import connect_async
>>> async def doctest_example():
...     conn = await connect_async("./.lancedb")
...     table = await conn.create_table("my_table", [{"vector": [99.0, 99.0]}])
...     plan = await table.query().nearest_to([1.0, 2.0]).explain_plan(True)
...     print(plan)
>>> asyncio.run(doctest_example()) # doctest: +ELLIPSIS, +NORMALIZE_WHITESPACE
ProjectionExec: expr=[vector@0 as vector, _distance@2 as _distance]
  GlobalLimitExec: skip=0, fetch=10
    FilterExec: _distance@2 IS NOT NULL
      SortExec: TopK(fetch=1), expr=[_distance@2 ASC NULLS LAST, _rowid@1 ASC NULLS LAST], preserve_partitioning=[false]
        KNNVectorDistance: metric=l2
          LanceRead: uri=..., projection=[vector], num_fragments=..., ...
<BLANKLINE>
<BLANKLINE>

Parameters
----------
verbose : bool, default False
    Use a verbose output format.

Returns
-------
plan : str
```

#### `LanceTakeQueryBuilder.fragment_ids(self, fragment_ids: 'List[int]') -> 'Self'`

```text
Restrict execution to the given Lance fragment ids.

Fragment selection is supported only by embedded plain-scan blob
queries through ``to_pandas()``. On that path, an empty list selects no
rows and missing ids raise ``ValueError``. Other terminals and remote
tables raise ``NotImplementedError`` before scanning instead of
silently scanning the full table. Blob-specific ``to_pandas()``
fallbacks keep their existing validation errors.
```

#### `LanceTakeQueryBuilder.output_schema(self) -> 'pa.Schema'`

```text
Return the output schema for the query

This does not execute the query.
```

#### `LanceTakeQueryBuilder.select(self, columns: 'Union[List[str], dict[str, str]]') -> 'Self'` (name used in intelkb)

```text
Return only the specified columns.

By default a query will return all columns from the table.  However, this can
have a very significant impact on latency.  LanceDb stores data in a columnar
fashion.  This
means we can finely tune our I/O to select exactly the columns we need.

As a best practice you should always limit queries to the columns that you need.
If you pass in a list of column names then only those columns will be
returned.

You can also use this method to create new "dynamic" columns based on your
existing columns. For example, you may not care about "a" or "b" but instead
simply want "a + b".  This is often seen in the SELECT clause of an SQL query
(e.g. `SELECT a+b FROM my_table`).

To create dynamic columns you can pass in a dict[str, str].  A column will be
returned for each entry in the map.  The key provides the name of the column.
The value is an SQL string used to specify how the column is calculated.

For example, an SQL query might state `SELECT a + b AS combined, c`.  The
equivalent input to this method would be `{"combined": "a + b", "c": "c"}`.

Columns will always be returned in the order given, even if that order is
different than the order used when adding the data.
```

#### `LanceTakeQueryBuilder.to_arrow(self, timeout: 'Optional[timedelta]' = None, *, blob_mode: 'BlobMode' = 'lazy') -> 'pa.Table'` (name used in intelkb)

```text
Execute the query and collect the results into an Apache Arrow Table.

This method will collect all results into memory before returning.  If
you expect a large number of results, you may want to use
[to_batches][lancedb.query.AsyncQueryBase.to_batches]

Parameters
----------
timeout: Optional[timedelta]
    The maximum time to wait for the query to complete.
    If not specified, no timeout is applied. If the query does not
    complete within the specified time, an error will be raised.
blob_mode: str, default "lazy"
    ``"lazy"`` returns blob v2 descriptors that carry the row id
    ``fetch_blobs`` reads. ``"descriptions"`` returns them without it.
    ``"bytes"`` is not supported for remote or pushdown blob queries.
```

#### `LanceTakeQueryBuilder.to_batches(self, *, max_batch_length: 'Optional[int]' = None, timeout: 'Optional[timedelta]' = None, blob_mode: 'BlobMode' = 'lazy') -> 'pa.RecordBatchReader'`

```text
Execute the query and return the results as an Apache Arrow RecordBatchReader.

Parameters
----------

max_batch_length: Optional[int]
    The maximum number of selected records in a single RecordBatch object.
    If not specified, a default batch length is used.
    It is possible for batches to be smaller than the provided length if the
    underlying data is stored in smaller chunks.
timeout: Optional[timedelta]
    The maximum time to wait for the query to complete.
    If not specified, no timeout is applied. If the query does not
    complete within the specified time, an error will be raised.
    The timeout also covers reading the batches, so consuming them
    slowly can exceed it.
blob_mode: str, default "lazy"
    Controls blob conversion as described in
    :meth:`AsyncQueryBase.to_batches`.
```

#### `LanceTakeQueryBuilder.to_list(self, timeout: 'Optional[timedelta]' = None, *, blob_mode: 'BlobMode' = 'lazy') -> 'List[dict]'` (name used in intelkb)

```text
Execute the query and return the results as a list of dictionaries.

Each list entry is a dictionary with the selected column names as keys,
or all table columns if `select` is not called. The vector and the "_distance"
fields are returned whether or not they're explicitly selected.

Parameters
----------
timeout: Optional[timedelta]
    The maximum time to wait for the query to complete.
    If not specified, no timeout is applied. If the query does not
    complete within the specified time, an error will be raised.
blob_mode: str, default "lazy"
    Passed through to :meth:`to_arrow`.
```

#### `LanceTakeQueryBuilder.to_pandas(self, flatten: 'Optional[Union[int, bool]]' = None, timeout: 'Optional[timedelta]' = None, *, blob_mode: 'BlobMode' = 'lazy', **kwargs) -> "'pd.DataFrame'"`

```text
Execute the query and collect the results into a pandas DataFrame.

This method will collect all results into memory before returning.  If you
expect a large number of results, you may want to use
[to_batches][lancedb.query.AsyncQueryBase.to_batches] and convert each batch to
pandas separately.

Examples
--------

>>> import asyncio
>>> from lancedb import connect_async
>>> async def doctest_example():
...     conn = await connect_async("./.lancedb")
...     table = await conn.create_table("my_table", data=[{"a": 1, "b": 2}])
...     async for batch in await table.query().to_batches():
...         batch_df = batch.to_pandas()
>>> asyncio.run(doctest_example())

Parameters
----------
flatten: Optional[Union[int, bool]]
    If flatten is True, flatten all nested columns.
    If flatten is an integer, flatten the nested columns up to the
    specified depth.
    If unspecified, do not flatten the nested columns.
timeout: Optional[timedelta]
    The maximum time to wait for the query to complete.
    If not specified, no timeout is applied. If the query does not
    complete within the specified time, an error will be raised.
blob_mode: str, default "lazy"
    Passed through to :meth:`AsyncQueryBase.to_pandas`.
**kwargs
    Forwarded to pyarrow.Table.to_pandas after query execution and
    optional flattening.
```

#### `LanceTakeQueryBuilder.to_polars(self, timeout: 'Optional[timedelta]' = None) -> "'pl.DataFrame'"`

```text
Execute the query and collect the results into a Polars DataFrame.

This method will collect all results into memory before returning.  If you
expect a large number of results, you may want to use
[to_batches][lancedb.query.AsyncQueryBase.to_batches] and convert each batch to
polars separately.

Parameters
----------
timeout: Optional[timedelta]
    The maximum time to wait for the query to complete.
    If not specified, no timeout is applied. If the query does not
    complete within the specified time, an error will be raised.

Examples
--------

>>> import asyncio
>>> import polars as pl
>>> from lancedb import connect_async
>>> async def doctest_example():
...     conn = await connect_async("./.lancedb")
...     table = await conn.create_table("my_table", data=[{"a": 1, "b": 2}])
...     async for batch in await table.query().to_batches():
...         batch_df = pl.from_arrow(batch)
>>> asyncio.run(doctest_example())
```

#### `LanceTakeQueryBuilder.to_query_object(self) -> 'Query'`


#### `LanceTakeQueryBuilder.use_rte(self, enable: 'bool') -> 'Self'`

```text
Control RTE LSM read routing for this query.

``False`` bypasses the RTE and reads the base table only, the escape
hatch for shapes the LSM scanner cannot honor (e.g. take-by-row-id).
```

#### `LanceTakeQueryBuilder.with_fragments(self, fragments: 'Any') -> 'Self'`

```text
Restrict execution to the given Lance fragments.

Fragment selection is supported only by embedded plain-scan blob
queries through ``to_pandas()``. Other terminals and remote tables
raise ``NotImplementedError`` before scanning instead of silently
scanning the full table. Blob-specific ``to_pandas()`` fallbacks keep
their existing validation errors.
```

#### `LanceTakeQueryBuilder.with_row_address(self, with_row_address: 'bool' = True) -> 'Self'`

```text
Include the _rowaddr column in scanner-backed plain query results.
```

#### `LanceTakeQueryBuilder.with_row_id(self) -> 'Self'`

```text
Include the _rowid column in the results.
```

### `lancedb._blob.BlobFile` (class)

Source: `lancedb/_blob.py:98`.

Signature: `BlobFile(inner) -> 'None'`

```text
Seekable lazy handle from :meth:`~lancedb.table.Table.fetch_blob_files`.

Bytes load on ``read``, ``read1``, ``read_range``, or ``read_ranges``, not
when the handle is opened. Range reads leave the cursor unchanged. Use
:meth:`aread` from async code.
```

Public members:


#### `BlobFile.__init__(self, inner) -> 'None'` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `BlobFile.aread(self) -> 'bytes'`


#### `BlobFile.close(self) -> 'None'` (name used in intelkb)

```text
Flush and close the IO object.

This method has no effect if the file is already closed.
```
- `closed` property

#### `BlobFile.fileno(self, /)` (name used in intelkb)

```text
Return underlying file descriptor if one exists.

Raise OSError if the IO object does not use a file descriptor.
```

#### `BlobFile.flush(self, /)` (name used in intelkb)

```text
Flush write buffers, if applicable.

This is not implemented for read-only and non-blocking streams.
```

#### `BlobFile.isatty(self, /)`

```text
Return whether this is an 'interactive' stream.

Return False if it can't be determined.
```

#### `BlobFile.read(self, size: 'Optional[int]' = -1) -> 'bytes'` (name used in intelkb)


#### `BlobFile.read1(self, size: 'Optional[int]' = -1) -> 'bytes'`

```text
Read up to ``size`` bytes with one underlying read.
```

#### `BlobFile.read_range(self, offset: 'int', length: 'int') -> 'bytes'`


#### `BlobFile.read_ranges(self, ranges: 'list[tuple[int, int]]') -> 'list[bytes]'`

```text
Read ``(offset, length)`` pairs without moving the cursor.
```

#### `BlobFile.readable(self) -> 'bool'`

```text
Return whether object was opened for reading.

If False, read() will raise OSError.
```

#### `BlobFile.readall(self) -> 'bytes'`

```text
Read until EOF, using multiple read() call.
```

#### `BlobFile.readinto(self, b: 'WriteableBuffer') -> 'int'`


#### `BlobFile.readline(self, size=-1, /)`

```text
Read and return a line from the stream.

If size is specified, at most size bytes will be read.

The line terminator is always b'\n' for binary files; for text
files, the newlines argument to open can be used to select the line
terminator(s) recognized.
```

#### `BlobFile.readlines(self, hint=-1, /)`

```text
Return a list of lines from the stream.

hint can be specified to control the number of lines read: no more
lines will be read if the total size (in bytes/characters) of all
lines so far exceeds hint.
```

#### `BlobFile.seek(self, offset: 'int', whence: 'int' = 0) -> 'int'` (name used in intelkb)

```text
Change the stream position to the given byte offset.

  offset
    The stream position, relative to 'whence'.
  whence
    The relative position to seek from.

The offset is interpreted relative to the position indicated by whence.
Values for whence are:

* os.SEEK_SET or 0 -- start of stream (the default); offset should be zero or positive
* os.SEEK_CUR or 1 -- current stream position; offset may be negative
* os.SEEK_END or 2 -- end of stream; offset is usually negative

Return the new absolute position.
```

#### `BlobFile.seekable(self) -> 'bool'`

```text
Return whether object supports random access.

If False, seek(), tell() and truncate() will raise OSError.
This method may need to do a test seek().
```

#### `BlobFile.set_buffer_size(self, size: 'int') -> 'None'`

```text
Set sequential read-ahead bytes (default 512 KiB); 0 disables it.

Changing the size discards unused prefetched bytes without moving the
cursor. Explicit ``read_range`` and ``read_ranges`` bypass read-ahead.
```

#### `BlobFile.size(self) -> 'int'` (name used in intelkb)


#### `BlobFile.tell(self) -> 'int'` (name used in intelkb)

```text
Return current stream position.
```

#### `BlobFile.truncate(self, size=None, /)` (name used in intelkb)

```text
Truncate file to size bytes.

File pointer is left unchanged. Size defaults to the current IO position
as reported by tell(). Return the new size.
```

#### `BlobFile.writable(self, /)`

```text
Return whether object was opened for writing.

If False, write() will raise OSError.
```

#### `BlobFile.write(...)` (name used in intelkb)


#### `BlobFile.writelines(self, lines, /)`

```text
Write a list of lines to stream.

Line separators are not added, so it is usual for each of the
lines provided to have a line separator at the end.
```

### `lancedb.cleanup.CleanupPlan` (class)

Source: `lancedb/cleanup.py:63`.

Signature: `CleanupPlan(format_version: int, source_version: int, min_age_seconds: int, cutoff_millis: int, versions_to_remove: int, bytes_to_remove: int) -> None`

```text
Read-only version-deletion estimates, excluding auxiliary sweeps.

No job or deletion snapshot is reserved. Execution plans current state again.
```

Public members:


#### `CleanupPlan.__init__(self, format_version: int, source_version: int, min_age_seconds: int, cutoff_millis: int, versions_to_remove: int, bytes_to_remove: int) -> None` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `CleanupPlan.from_json(raw: str) -> 'CleanupPlan'`


### `lancedb.cleanup.CleanupResult` (class)

Source: `lancedb/cleanup.py:11`.

Signature: `CleanupResult(format_version: int, min_age_seconds: int, statistics_complete: bool, old_versions: Optional[int] = None, bytes_removed: Optional[int] = None, failed_deletes: Optional[int] = None) -> None`

```text
Version-deletion outcome, excluding best-effort auxiliary sweeps.

Unknown totals after retry/recovery are None, never fabricated zeroes.
Completion does not guarantee that every orphaned file was reclaimed.
```

Public members:


#### `CleanupResult.__init__(self, format_version: int, min_age_seconds: int, statistics_complete: bool, old_versions: Optional[int] = None, bytes_removed: Optional[int] = None, failed_deletes: Optional[int] = None) -> None` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```
- `bytes_removed` = NoneType
- `failed_deletes` = NoneType

#### `CleanupResult.from_json(raw: str) -> 'CleanupResult'`

```text
Decode the versioned contract, preserving unknown measurements.
```
- `old_versions` = NoneType

### `lancedb.compaction.CompactionResult` (class)

Source: `lancedb/compaction.py:11`.

Signature: `CompactionResult(partial_commit: bool, rows_succeeded: int, rows_failed: int, completion_percentage: float, more_work: bool = False, files_added: Optional[int] = None, files_removed: Optional[int] = None, fragments_added: Optional[int] = None, fragments_removed: Optional[int] = None) -> None`

```text
Actual committed outcome of one remote compaction invocation.

``rows_failed`` counts planned live rows that were not committed, including
partial progress. ``more_work`` means a bounded run left eligible work for
another invocation. File/fragment counts are None if an older worker did
not report them; they are never inferred from unrelated table versions.
File counts include deletion files as well as data files.
```

Public members:


#### `CompactionResult.__init__(self, partial_commit: bool, rows_succeeded: int, rows_failed: int, completion_percentage: float, more_work: bool = False, files_added: Optional[int] = None, files_removed: Optional[int] = None, fragments_added: Optional[int] = None, fragments_removed: Optional[int] = None) -> None` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```
- `files_added` = NoneType
- `files_removed` = NoneType
- `fragments_added` = NoneType
- `fragments_removed` = NoneType

#### `CompactionResult.from_json(raw: str) -> 'CompactionResult'`

```text
Decode a server result, ignoring additive fields from newer servers.
```
- `more_work` = bool


## Modules intelkb imports from: public names

### `lancedb`

- `AsyncCatalog` (class): An asynchronous remote catalog returned by [connect_catalog_async][lancedb.connect_catalog_async].
- `AsyncConnection` (class): An active LanceDB connection
- `AsyncFunctionErrors` (class): Current Function failures returned by an asynchronous table.
- `AsyncJob` (class): A handle to an operation that may still be running.
- `AsyncLanceNamespaceDBConnection` (class): An async LanceDB connection that uses a namespace for table management.
- `AsyncMaterializedView` (class): A handle on a materialized view: its table plus its definition.
- `AsyncSqlQuery` (class): A handle to a submitted SQL query on an asynchronous connection.
- `AsyncTable` (class): An AsyncTable is a collection of Records in a LanceDB Database.
- `BasePath` (class): A storage base registered on a table at creation time.
- `BlobType` (class): lance.blob.v2 extension type used when pylance is not installed.
- `Catalog` (class): A synchronous remote catalog returned by [connect_catalog][lancedb.connect_catalog].
- `CompactionOptions` (class): Options that control file compaction during table optimization.
- `DBConnection` (class): An active LanceDB connection interface.
- `Expr` (class): A type-safe expression node.
- `FtsToken` (class)
- `FunctionColumnAutoRefreshStatus` (class): Automatic-refresh projection for a Function output.
- `FunctionColumnLastRefreshJob` (class): Latest matching refresh Job projected for a Function output.
- `FunctionColumnStatus` (class): Exact four-way status of one Function output at one table version.
- `FunctionColumnVersionStatus` (class): Exact immutable Function revision attached to a table output.
- `FunctionErrorGroup` (class): A grouped cause among returned Function failures.
- `FunctionErrors` (class): Current failures with grouped causes and synchronous source-row lookup.
- `FunctionProvenance` (class): A bounded per-row producing-version listing for a table snapshot.
- `FunctionValueProvenance` (class): The Function version and job that produced one stored value.
- `Job` (class): Synchronous counterpart of `AsyncJob` with the same result type.
- `JobState` (class): Detailed lifecycle of one attempt, retaining unknown future values.
- `LanceDBConnection` (class): A connection to a LanceDB database.
- `LanceNamespaceDBConnection` (class): A LanceDB connection that uses a namespace for table management.
- `MaterializedView` (class): Synchronous variant of [AsyncMaterializedView][lancedb.materialized_view.AsyncMaterializedView].
- `MaterializedViewDefinition` (class): The query that defines a materialized view, as stored::
- `PropertyGraph` (class): Synchronous variant of [AsyncPropertyGraph][lancedb.graph.AsyncPropertyGraph].
- `PropertyGraphDescription` (class): What a database records about one property graph.
- `RTEWriteSpec` (class): Specification enabling the realtime engine (RTE), which routes `merge_insert` through Lance's MemWAL LSM-style write path.
- `RemoteDBConnection` (class): A connection to a LanceDB Enterprise database.
- `Session` (class): A session for managing caches and object stores across LanceDB operations.
- `SqlQuery` (class): Synchronous counterpart of :class:`AsyncQuery`.
- `Table` (class): A Table is a collection of Records in a LanceDB Database.
- `URI(*args, **kwargs)` (function)
- `ViewDescription` (class): What a database records about one view.
- `blob(name: str, nullable: bool = True, *, inline_size_threshold: Optional[int] = None, dedicated_size_threshold: Optional[int] = None, pack_file_size_threshold: Optional[int] = None) -> pyarrow.lib.Field` (function): Create a Lance blob v2 column field.
- `blob_uri_array(uris: Iterable[Optional[str]], *, positions: Optional[Iterable[Optional[int]]] = None, sizes: Optional[Iterable[Optional[int]]] = None) -> pyarrow.lib.ExtensionArray` (function): Build a Lance blob v2 extension array from external URIs.
- `col(name: 'str') -> 'Expr'` (function): Reference a table column by name.
- `connect(uri: Union[str, pathlib.Path, NoneType] = None, *, api_key: Optional[str] = None, region: str = 'us-east-1', host_override: Optional[str] = None, sql_host_override: Optional[str] = None, read_consistency_interval: Optional[datetime.timedelta] = None, request_thread_pool: Union[int, concurrent.futures.thread.ThreadPoolExecutor, NoneType] = None, client_config: Union[lancedb.remote.ClientConfig, Dict[str, Any], NoneType] = None, storage_options: Optional[Dict[str, str]] = None, session: Optional[lancedb._lancedb.Session] = None, manifest_enabled: bool = False, namespace_client_impl: Optional[str] = None, namespace_client_properties: Optional[Dict[str, str]] = None, namespace_client_pushdown_operations: Optional[List[str]] = None, **kwargs: Any) -> lancedb.db.DBConnection` (function): Connect to a LanceDB database.
- `connect_async(uri: Union[str, pathlib.Path], *, api_key: Optional[str] = None, region: str = 'us-east-1', host_override: Optional[str] = None, sql_host_override: Optional[str] = None, read_consistency_interval: Optional[datetime.timedelta] = None, client_config: Union[lancedb.remote.ClientConfig, Dict[str, Any], NoneType] = None, storage_options: Optional[Dict[str, str]] = None, session: Optional[lancedb._lancedb.Session] = None, manifest_enabled: bool = False, namespace_client_properties: Optional[Dict[str, str]] = None, oauth_config=None) -> lancedb.db.AsyncConnection` (function): Connect to a LanceDB database.
- `connect_catalog(uri: Union[str, pathlib.Path, NoneType] = None, *, api_key: Optional[str] = None, region: Optional[str] = None, host_override: Optional[str] = None, sql_host_override: Optional[str] = None, read_consistency_interval: Optional[datetime.timedelta] = None, request_thread_pool: Union[int, concurrent.futures.thread.ThreadPoolExecutor, NoneType] = None, client_config: Union[lancedb.remote.ClientConfig, dict[str, Any], NoneType] = None, storage_options: Optional[dict[str, str]] = None, session: Optional[lancedb._lancedb.Session] = None, manifest_enabled: bool = False, namespace_client_impl: Optional[str] = None, namespace_client_properties: Optional[dict[str, str]] = None, namespace_client_pushdown_operations: Optional[list[str]] = None, oauth_config: Optional[lancedb.remote.oauth.OAuthConfig] = None, **kwargs: Any) -> lancedb.catalog.Catalog` (function): Connect synchronously to a root catalog using database connection settings.
- `connect_catalog_async(uri: Union[str, pathlib.Path, NoneType] = None, *, api_key: Optional[str] = None, region: Optional[str] = None, host_override: Optional[str] = None, sql_host_override: Optional[str] = None, read_consistency_interval: Optional[datetime.timedelta] = None, client_config: Union[lancedb.remote.ClientConfig, dict[str, Any], NoneType] = None, storage_options: Optional[dict[str, str]] = None, session: Optional[lancedb._lancedb.Session] = None, manifest_enabled: bool = False, namespace_client_properties: Optional[dict[str, str]] = None, oauth_config: Optional[lancedb.remote.oauth.OAuthConfig] = None) -> lancedb.catalog.AsyncCatalog` (function): Connect to a server's root catalog using database connection settings.
- `connect_namespace(namespace_client_impl: 'str', namespace_client_properties: 'Dict[str, str]', *, read_consistency_interval: 'Optional[timedelta]' = None, storage_options: 'Optional[Dict[str, str]]' = None, session: 'Optional[Session]' = None, namespace_client_pushdown_operations: 'Optional[List[str]]' = None) -> 'LanceNamespaceDBConnection'` (function): Connect to a LanceDB database through a namespace.
- `connect_namespace_async(namespace_client_impl: 'str', namespace_client_properties: 'Dict[str, str]', *, read_consistency_interval: 'Optional[timedelta]' = None, storage_options: 'Optional[Dict[str, str]]' = None, session: 'Optional[Session]' = None, namespace_client_pushdown_operations: 'Optional[List[str]]' = None) -> 'AsyncLanceNamespaceDBConnection'` (function): Connect to a LanceDB database through a namespace (returns async connection).
- `func(name: 'str', *args: 'ExprLike') -> 'Expr'` (function): Call an arbitrary SQL function by name.
- `lit(value: 'Union[bool, int, float, str, bytes, date, datetime, Decimal, None]') -> 'Expr'` (function): Create a literal (constant) value expression.
- `sanitize_uri(uri: Union[str, pathlib.Path]) -> str` (function)
- `tokenize(query: str, *, base_tokenizer: Union[Literal['simple', 'raw', 'whitespace', 'ngram', 'icu', 'icu/split'], str] = 'simple', language: str = 'English', max_token_length: Optional[int] = 40, lower_case: bool = True, stem: Optional[bool] = None, remove_stop_words: Optional[bool] = None, custom_stop_words: Optional[List[str]] = None, ascii_folding: bool = True, ngram_min_length: int = 3, ngram_max_length: int = 3, prefix_only: bool = False, analyzer: Optional[Literal['text', 'code']] = None, split_identifiers: Optional[bool] = None, split_on_numerics: Optional[bool] = None, preserve_original: Optional[bool] = None, index_operators: Optional[bool] = None) -> Iterable[lancedb._lancedb.FtsToken]` (function): Tokenize a full-text search query using an explicit tokenizer.
- `vector(dimension: int, value_type: pyarrow.lib.DataType = DataType(float)) -> pyarrow.lib.DataType` (function): A help function to create a vector type.
