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
from typing import Optional

from google.cloud import documentai  # type: ignore
from google.api_core.client_options import ClientOptions
from google.protobuf.json_format import MessageToDict
import time
import json


# TODO(developer): Uncomment these variables before running the sample.
project_id = "93901024959"
location = "us" # Format is "us" or "eu"
processor_id = "c2e9b976dc4e189e" # Create processor before running sample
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

    # For more information: https://cloud.google.com/document-ai/docs/reference/rest/v1/ProcessOptions
    # Optional: Additional configurations for processing.
    process_options = documentai.ProcessOptions(
        # Process only specific pages
        individual_page_selector=documentai.ProcessOptions.IndividualPageSelector(
            pages=[1]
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

    parser = argparse.ArgumentParser(description="Run Document AI processing")
    parser.add_argument("--project_id", default=project_id)
    parser.add_argument("--location", default=location)
    parser.add_argument("--processor_id", default=processor_id)
    parser.add_argument("--file_path", default=file_path)
    parser.add_argument("--mime_type", default=mime_type)
    parser.add_argument("--field_mask", default=field_mask)
    parser.add_argument("--processor_version_id", default=None)
    parser.add_argument("--output_json_path", default=None)
    args = parser.parse_args()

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
            process_document_sample(
                project_id=args.project_id,
                location=args.location,
                processor_id=args.processor_id,
                file_path=args.file_path,
                mime_type=args.mime_type,
                field_mask=args.field_mask,
                processor_version_id=args.processor_version_id,
                output_json_path=args.output_json_path,
            )
        except Exception as e:
            print("Processing failed:")
            traceback.print_exc()
# [END documentai_process_document]