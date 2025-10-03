# Copyright 2020 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#

# [START documentai_process_document]
from typing import Optional, List

from google.cloud import documentai  # type: ignore
from google.api_core.client_options import ClientOptions
from google.protobuf.json_format import MessageToDict
import time
import json


# TODO(developer): Uncomment these variables before running the sample.
project_id = "93901024959"
location = "us" # Format is "us" or "eu"
processor_id = "20794cdb502a11cf" # Create processor before running sample
file_path = "demo.pdf"
mime_type = "application/pdf" # Refer to https://cloud.google.com/document-ai/docs/file-types for supported file types
field_mask = "text,entities,pages.pageNumber"  # Optional. The fields to return in the Document object.
# processor_version_id = "YOUR_PROCESSOR_VERSION_ID" # Optional. Processor version to use


def process_document_sample(
    project_id: str,
    location: str,
    processor_id: str,
    file_path: str,
    mime_type: str,
    field_mask: Optional[str] = None,
    processor_version_id: Optional[str] = None,
    output_json_path: Optional[str] = None,
    pages_to_process: Optional[List[int]] = None,
) -> None:
    # You must set the `api_endpoint` if you use a location other than "us".
    opts = ClientOptions(api_endpoint=f"{location}-documentai.googleapis.com")
    client = documentai.DocumentProcessorServiceClient(client_options=opts)

    if processor_version_id:
        # The full resource name of the processor version, e.g.:
        # `projects/{project_id}/locations/{location}/processors/{processor_id}/processorVersions/{processor_version_id}`
        name = client.processor_version_path(
            project_id, location, processor_id, processor_version_id
        )
    else:
        # The full resource name of the processor, e.g.:
        # `projects/{project_id}/locations/{location}/processors/{processor_id}`
        name = client.processor_path(project_id, location, processor_id)

    # Read the file into memory
    with open(file_path, "rb") as image:
        image_content = image.read()

    # Load binary data
    raw_document = documentai.RawDocument(content=image_content, mime_type=mime_type)

    # Configure process_options: if pages_to_process provided, use IndividualPageSelector
    process_options = None
    if pages_to_process:
        process_options = documentai.ProcessOptions(
            individual_page_selector=documentai.ProcessOptions.IndividualPageSelector(
                pages=pages_to_process
            )
        )

    # Configure the process request
    request = documentai.ProcessRequest(
        name=name,
        raw_document=raw_document,
        field_mask=field_mask,
        process_options=process_options,
    )

    # Measure times: overall and the API call alone
    overall_start = time.perf_counter()
    api_start = time.perf_counter()
    result = client.process_document(request=request)
    api_elapsed = time.perf_counter() - api_start
    overall_elapsed = time.perf_counter() - overall_start

    # For a full list of `Document` object attributes, reference:
    # https://cloud.google.com/document-ai/docs/reference/rest/v1/Document
    document = result.document

    # Convert protobuf Document to Python dict then to JSON
    try:
        doc_dict = MessageToDict(document)
    except Exception:
        # Fallback: include raw text only if conversion fails
        doc_dict = {"text": document.text}

    json_str = json.dumps(doc_dict, indent=2, ensure_ascii=False)

    # Print timing and brief info
    print(f"API process_document time: {api_elapsed:.3f} s")
    print(f"Total elapsed time: {overall_elapsed:.3f} s")
    print(f"Extracted document JSON size: {len(json_str)} bytes")

    # Optionally save JSON to file
    if output_json_path:
        with open(output_json_path, "w", encoding="utf-8") as f:
            f.write(json_str)
        print(f"Saved extracted JSON to: {output_json_path}")
    else:
        # If no output file requested, print the JSON (be careful for large docs)
        print(json_str)


if __name__ == "__main__":
    import argparse
    import os
    import traceback
    import json
    from typing import List

    parser = argparse.ArgumentParser(description="Run Document AI processing")
    parser.add_argument("--project_id", default=project_id)
    parser.add_argument("--location", default=location)
    parser.add_argument("--processor_id", default=processor_id)
    parser.add_argument("--file_path", default=file_path)
    parser.add_argument("--mime_type", default=mime_type)
    parser.add_argument("--field_mask", default=field_mask)
    parser.add_argument("--processor_version_id", default=None)
    parser.add_argument("--output_json_path", default="extracted_document.json")
    parser.add_argument("--max_pages_per_request", type=int, default=15,
                        help="Document AI page limit per request (default 30)")
    args = parser.parse_args()

    def merge_json_files(file_paths: List[str], output_dir: str):
        """
        Merge groups of 4 JSON files into a single JSON file stored in output_dir.
        Each merged file is a JSON array of the individual JSON objects.
        """
        os.makedirs(output_dir, exist_ok=True)
        # process in groups of 4
        for i in range(0, len(file_paths), 4):
            group = file_paths[i : i + 4]
            merged = []
            for fp in group:
                try:
                    with open(fp, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        merged.append(data)
                except Exception as e:
                    print(f"Warning: failed to read {fp}: {e}")
            if merged:
                # name merged file by first and last of group (keeping original numeric suffix if present)
                base_names = [os.path.splitext(os.path.basename(p))[0] for p in group]
                out_name = f"merged_{base_names[0]}__{base_names[-1]}.json"
                out_path = os.path.join(output_dir, out_name)
                try:
                    with open(out_path, "w", encoding="utf-8") as f:
                        json.dump(merged, f, ensure_ascii=False, indent=2)
                    print(f"Merged {len(group)} files -> {out_path}")
                except Exception as e:
                    print(f"Failed to write merged file {out_path}: {e}")

    # Quick checks
    if not os.path.isfile(args.file_path):
        print(f"File not found: {args.file_path}")
    else:
        try:
            print("Starting Document AI processing...")
            print(f"Using file: {args.file_path}")
            # Ensure GOOGLE_APPLICATION_CREDENTIALS is set in env if needed
            creds = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
            if not creds:
                print("Warning: GOOGLE_APPLICATION_CREDENTIALS not set (will use default ADC if available).")

            # Count PDF pages using pypdf
            try:
                from pypdf import PdfReader
            except ImportError:
                print("Please install pypdf to enable automatic splitting: pip install pypdf")
                raise

            reader = PdfReader(args.file_path)
            total_pages = len(reader.pages)
            page_limit = args.max_pages_per_request

            if total_pages <= page_limit:
                # Single request
                process_document_sample(
                    project_id=args.project_id,
                    location=args.location,
                    processor_id=args.processor_id,
                    file_path=args.file_path,
                    mime_type=args.mime_type,
                    field_mask=args.field_mask,
                    processor_version_id=args.processor_version_id,
                    output_json_path=args.output_json_path,
                    pages_to_process=None,
                )
            else:
                # Split into chunks of at most page_limit
                base, ext = os.path.splitext(args.output_json_path)
                produced_files: List[str] = []
                for start in range(1, total_pages + 1, page_limit):
                    end = min(start + page_limit - 1, total_pages)
                    pages = list(range(start, end + 1))
                    out_path = f"{base}_{start:03d}-{end:03d}{ext}"
                    print(f"Processing pages {start}-{end} -> {out_path}")
                    process_document_sample(
                        project_id=args.project_id,
                        location=args.location,
                        processor_id=args.processor_id,
                        file_path=args.file_path,
                        mime_type=args.mime_type,
                        field_mask=args.field_mask,
                        processor_version_id=args.processor_version_id,
                        output_json_path=out_path,
                        pages_to_process=pages,
                    )
                    produced_files.append(out_path)

                # If at least 4 produced files, merge in groups of 4 into a separate folder
                if produced_files:
                    merged_dir = os.path.join(os.path.dirname(args.output_json_path) or ".", "merged_results")
                    if len(produced_files) >= 4:
                        merge_json_files(produced_files, merged_dir)
                    else:
                        print(f"Produced {len(produced_files)} files (<4); skipping merge.")
        except Exception:
            print("Processing failed:")
            traceback.print_exc()
# [END documentai_process_document]