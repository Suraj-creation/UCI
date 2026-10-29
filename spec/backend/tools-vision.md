# Vision parsing and geometry helpers

## Overview

Vision support parses output blocks, validates GeoGebra commands, converts coordinate systems and prepares image inputs. It is consumed by vision_solver and image-based analysis tools.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/tools/vision/__init__.py](../../deeptutor/tools/vision/__init__.py) | Vision tools for image processing and GeoGebra support. |
| [deeptutor/tools/vision/block_parser.py](../../deeptutor/tools/vision/block_parser.py) | Parser for GGBScript code blocks in LLM output. |
| [deeptutor/tools/vision/coord_transform.py](../../deeptutor/tools/vision/coord_transform.py) | Coordinate transformation utilities. |
| [deeptutor/tools/vision/ggb_validator.py](../../deeptutor/tools/vision/ggb_validator.py) | GeoGebra command validator and fixer. |
| [deeptutor/tools/vision/image_utils.py](../../deeptutor/tools/vision/image_utils.py) | Image processing utilities - URL download and format conversion. |

## Interface

- `class BlockType(str, Enum)` [deeptutor/tools/vision/block_parser.py:BlockType] — Types of special blocks in the response.
- `class GGBBlock()` [deeptutor/tools/vision/block_parser.py:GGBBlock] — Represents a parsed GeoGebra script block.
- `class ParsedContent()` [deeptutor/tools/vision/block_parser.py:ParsedContent] — Result of parsing LLM output.
- `parse_ggb_blocks(text: str) -> ParsedContent` [deeptutor/tools/vision/block_parser.py:parse_ggb_blocks] — Parse text to extract GeoGebra script blocks and regular text. Args: text: The full text response from the LLM Returns: ParsedContent containing text segments and GGB blocks
- `class StreamingBlockParser()` [deeptutor/tools/vision/block_parser.py:StreamingBlockParser] — Stateful parser for streaming LLM output. Handles incremental parsing of text chunks.
- `class ImageDimensions()` [deeptutor/tools/vision/coord_transform.py:ImageDimensions] — Image dimensions.
- `class GGBCoordSystem()` [deeptutor/tools/vision/coord_transform.py:GGBCoordSystem] — GeoGebra coordinate system range.
- `class Point()` [deeptutor/tools/vision/coord_transform.py:Point] — 2D point.
- `bbox_to_ggb(bbox_x: float, bbox_y: float, img_dimensions: ImageDimensions, ggb_coord: GGBCoordSystem | None=None) -> Point` [deeptutor/tools/vision/coord_transform.py:bbox_to_ggb] — Convert BBox pixel coordinates to GeoGebra math coordinates. Args: bbox_x: BBox X coordinate (pixels) bbox_y: BBox Y coordinate (pixels) img_dimensions: Image dimensions ggb_coord: GeoGebra coordinate range, default [-10, 10] x [-8, 8] Returns: Point in GeoGebra coordinate system
- `ggb_to_bbox(ggb_x: float, ggb_y: float, img_dimensions: ImageDimensions, ggb_coord: GGBCoordSystem | None=None) -> Point` [deeptutor/tools/vision/coord_transform.py:ggb_to_bbox] — Convert GeoGebra math coordinates to BBox pixel coordinates. Args: ggb_x: GeoGebra X coordinate ggb_y: GeoGebra Y coordinate img_dimensions: Image dimensions ggb_coord: GeoGebra coordinate range, default [-10, 10] x [-8, 8] Returns: Point in BBox pixel coordinate system
- `convert_bbox_elements_to_ggb(bbox_output: dict, ggb_coord: GGBCoordSystem | None=None) -> dict` [deeptutor/tools/vision/coord_transform.py:convert_bbox_elements_to_ggb] — Batch convert all element coordinates in BBox output. Args: bbox_output: BBox node output ggb_coord: GeoGebra coordinate range Returns: Converted BBox output (with ggb_position fields)
- `validate_point_in_bounds(point: Point, ggb_coord: GGBCoordSystem | None=None, tolerance: float=0.1) -> tuple[bool, str]` [deeptutor/tools/vision/coord_transform.py:validate_point_in_bounds] — Validate if point is within GeoGebra coordinate bounds. Args: point: Point to validate ggb_coord: Coordinate range tolerance: Boundary tolerance Returns: (is_valid, error_message)
- `calculate_distance(p1: Point, p2: Point) -> float` [deeptutor/tools/vision/coord_transform.py:calculate_distance] — Calculate distance between two points.
- `calculate_midpoint(p1: Point, p2: Point) -> Point` [deeptutor/tools/vision/coord_transform.py:calculate_midpoint] — Calculate midpoint of two points.
- `is_perpendicular(p1: Point, p2: Point, p3: Point, p4: Point, tolerance: float=0.01) -> bool` [deeptutor/tools/vision/coord_transform.py:is_perpendicular] — Check if two segments are perpendicular. Segment 1: p1 -> p2 Segment 2: p3 -> p4
- `is_parallel(p1: Point, p2: Point, p3: Point, p4: Point, tolerance: float=0.01) -> bool` [deeptutor/tools/vision/coord_transform.py:is_parallel] — Check if two segments are parallel. Segment 1: p1 -> p2 Segment 2: p3 -> p4
- `suggest_coord_system(bbox_output: dict, padding_ratio: float=0.2) -> GGBCoordSystem` [deeptutor/tools/vision/coord_transform.py:suggest_coord_system] — Suggest appropriate GeoGebra coordinate range based on BBox output. Args: bbox_output: BBox node output padding_ratio: Boundary padding ratio Returns: Suggested coordinate range
- `format_ggb_point(point: Point, name: str='', decimals: int=2) -> str` [deeptutor/tools/vision/coord_transform.py:format_ggb_point] — Format as GeoGebra point definition command. Args: point: Point coordinates name: Point name (optional) decimals: Decimal places Returns: GeoGebra command string
- `format_set_coord_system(ggb_coord: GGBCoordSystem, decimals: int=0) -> str` [deeptutor/tools/vision/coord_transform.py:format_set_coord_system] — Format as SetCoordSystem command.
- `class ValidationResult()` [deeptutor/tools/vision/ggb_validator.py:ValidationResult] — Result of validating a GeoGebra command.
- `fix_brackets(command: str) -> tuple[str, list[str]]` [deeptutor/tools/vision/ggb_validator.py:fix_brackets] — Fix commands that use parentheses instead of square brackets. Args: command: A single GeoGebra command Returns: Tuple of (fixed command, list of warnings)
- `fix_common_mistakes(command: str) -> tuple[str, list[str]]` [deeptutor/tools/vision/ggb_validator.py:fix_common_mistakes] — Fix common LLM mistakes in GeoGebra commands. Args: command: A single GeoGebra command Returns: Tuple of (fixed command, list of warnings)
- `validate_equation_format(command: str) -> tuple[str, list[str]]` [deeptutor/tools/vision/ggb_validator.py:validate_equation_format] — Validate and fix equation formats. Args: command: A single GeoGebra command Returns: Tuple of (fixed command, list of warnings)
- `validate_text_command(command: str) -> tuple[str, list[str], list[str]]` [deeptutor/tools/vision/ggb_validator.py:validate_text_command] — Validate a ``Text`` command for arity and LaTeX balance. GeoGebra also accepts a one-argument form, a two-argument substitution Boolean, and a six-argument form with horizontal/vertical alignment. The common invented form ``Text[<string>, <x>, <y>]`` is repaired into a two-argument point when bot...
- `validate_command(command: str) -> ValidationResult` [deeptutor/tools/vision/ggb_validator.py:validate_command] — Validate and fix a single GeoGebra command. Args: command: A single GeoGebra command Returns: ValidationResult with the fixed command and any warnings/errors
- `validate_ggbscript(script: str) -> tuple[str, list[str], list[str]]` [deeptutor/tools/vision/ggb_validator.py:validate_ggbscript] — Validate and fix a complete GGBScript. Args: script: The full GeoGebra script content Returns: Tuple of (fixed script, list of all warnings, list of all errors)
- `get_command_help(command_name: str) -> str | None` [deeptutor/tools/vision/ggb_validator.py:get_command_help] — Get help text for a GeoGebra command. Args: command_name: The name of the command Returns: Help text or None if command not found
- `class ImageError(Exception)` [deeptutor/tools/vision/image_utils.py:ImageError] — Image processing error.
- `is_valid_image_url(url: str) -> bool` [deeptutor/tools/vision/image_utils.py:is_valid_image_url] — Check if a URL is valid for images. Args: url: URL to check Returns: True if valid URL format
- `is_base64_image(data: str) -> bool` [deeptutor/tools/vision/image_utils.py:is_base64_image] — Check if data is base64 encoded image. Args: data: Data to check Returns: True if data:image/...;base64,... format
- `async fetch_image_from_url(url: str) -> tuple[bytes, str]` [deeptutor/tools/vision/image_utils.py:fetch_image_from_url] — Download image from URL. Args: url: Image URL Returns: (image bytes, MIME type) Raises: ImageError: If download fails or format unsupported
- `guess_image_type_from_url(url: str) -> str` [deeptutor/tools/vision/image_utils.py:guess_image_type_from_url] — Infer image type from URL. Args: url: Image URL Returns: Inferred MIME type
- `image_bytes_to_base64(content: bytes, mime_type: str) -> str` [deeptutor/tools/vision/image_utils.py:image_bytes_to_base64] — Convert image bytes to base64 data URL. Args: content: Image binary data mime_type: MIME type Returns: data:image/...;base64,... format string
- `async url_to_base64(url: str) -> str` [deeptutor/tools/vision/image_utils.py:url_to_base64] — Convert image URL to base64 data URL. Args: url: Image URL Returns: data:image/...;base64,... format string Raises: ImageError: If download or conversion fails
- `async resolve_image_input(image_base64: str | None=None, image_url: str | None=None) -> str | None` [deeptutor/tools/vision/image_utils.py:resolve_image_input] — Resolve image input to base64 format. Prioritizes image_base64, falls back to downloading from image_url. Args: image_base64: Base64 format image data image_url: Image URL Returns: Base64 format image data, or None if no image Raises: ImageError: If URL download or conversion fails

## Depends on / used by

No absolute `deeptutor.*` import outside this boundary is declared by the owned Python files; resource consumers are described in the overview.

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/visualizers/builtin.py](../../deeptutor/visualizers/builtin.py).

## Invariants

- Parsing/validation returns explicit validity/results; a syntactically present block is not equivalent to an accepted GeoGebra command. Coordinate conversion must use the image and target-space parameters supplied to the helper.

## Side Effects

- Image helpers fetch remote image URLs over HTTP and convert bytes/data URLs. Parser, coordinate and validator operations work on in-memory values. The package does not itself persist durable turn state.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/tools/vision`. These commands are documented, not executed here.
