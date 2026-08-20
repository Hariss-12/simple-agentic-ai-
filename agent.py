import ast
import operator
import json
import os
import threading

from pathlib import Path
from urllib.parse import urlparse, parse_qs
from urllib.request import Request, urlopen
from http.server import BaseHTTPRequestHandler, HTTPServer

import ollama
from dotenv import load_dotenv
from tavily import TavilyClient


# ============================================================
# 1. LOAD ENVIRONMENT VARIABLES
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

ENV_FILE = BASE_DIR / ".env"

load_dotenv(ENV_FILE)

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
LOCAL_API_KEY = os.getenv("LOCAL_API_KEY")

if not TAVILY_API_KEY:
    raise ValueError(
        f"TAVILY_API_KEY not found in {ENV_FILE}"
    )

if not LOCAL_API_KEY:
    raise ValueError(
        f"LOCAL_API_KEY not found in {ENV_FILE}"
    )

# Tavily client
tavily = TavilyClient(api_key=TAVILY_API_KEY)


# ============================================================
# 2. OLLAMA MODEL
# ============================================================

MODEL = "qwen3:latest"


# ============================================================
# 3. YOUR OWN DATA
# ============================================================

MY_DATA = {
    "name": "Hariss",


    "college_name": "VCET",

    "course": "Information Technology",
    "year": "2024-2028",
    "skill": "Python",
    "project": "Agentic AI Calculator",
    "interest": "Artificial Intelligence",

    # -------------------------
    # Attendance
    # -------------------------
    "total_working_days": 300,
    "days_attended": 270,

    # -------------------------
    # Marks - 5 Subjects
    # -------------------------
    "subject_1": {
        "name": "Python",
        "marks": 85
    },

    "subject_2": {
        "name": "Database Management Systems",
        "marks": 78
    },

    "subject_3": {
        "name": "Operating Systems",
        "marks": 82
    },

    "subject_4": {
        "name": "Computer Networks",
        "marks": 74
    },

    "subject_5": {
        "name": "Artificial Intelligence",
        "marks": 88
    }
}


# ============================================================
# 4. LOCAL API SERVER
# ============================================================

class LocalAPIHandler(BaseHTTPRequestHandler):

    def do_GET(self):

        parsed_url = urlparse(self.path)

        # Only allow /api/data
        if parsed_url.path != "/api/data":

            self.send_response(404)

            self.send_header(
                "Content-Type",
                "application/json"
            )

            self.end_headers()

            response = {
                "error": "Endpoint not found"
            }

            self.wfile.write(
                json.dumps(response).encode()
            )

            return

        # Read API key
        received_key = self.headers.get("X-API-Key")

        # Check API key
        if received_key != LOCAL_API_KEY:

            self.send_response(401)

            self.send_header(
                "Content-Type",
                "application/json"
            )

            self.end_headers()

            response = {
                "error": "Unauthorized"
            }

            self.wfile.write(
                json.dumps(response).encode()
            )

            return

        # Read requested field
        query_parameters = parse_qs(
            parsed_url.query
        )

        field = query_parameters.get(
            "field",
            [None]
        )[0]

        # Return one field
        if field:

            if field not in MY_DATA:

                response = {
                    "error": f"Field '{field}' not found"
                }

            else:

                response = {
                    field: MY_DATA[field]
                }

        # Return all data
        else:

            response = MY_DATA

        self.send_response(200)

        self.send_header(
            "Content-Type",
            "application/json"
        )

        self.end_headers()

        self.wfile.write(
            json.dumps(response).encode()
        )

    # Stop HTTP server logging
    def log_message(self, format, *args):
        return


def start_local_api():

    server = HTTPServer(
        ("127.0.0.1", 8000),
        LocalAPIHandler
    )

    thread = threading.Thread(
        target=server.serve_forever,
        daemon=True
    )

    thread.start()

    return server


# ============================================================
# 5. CALCULATOR TOOL
# ============================================================

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def evaluate(node):

    # Number
    if isinstance(node, ast.Constant):

        if isinstance(node.value, (int, float)):
            return node.value

        raise ValueError(
            "Only numbers are allowed."
        )

    # Binary operation
    if isinstance(node, ast.BinOp):

        left = evaluate(node.left)
        right = evaluate(node.right)

        operation = OPERATORS.get(
            type(node.op)
        )

        if operation is None:
            raise ValueError(
                "Operation is not allowed."
            )

        return operation(left, right)

    # Positive / negative numbers
    if isinstance(node, ast.UnaryOp):

        operation = OPERATORS.get(
            type(node.op)
        )

        if operation is None:
            raise ValueError(
                "Operation is not allowed."
            )

        return operation(
            evaluate(node.operand)
        )

    raise ValueError(
        "Invalid mathematical expression."
    )


def calculate(expression):

    try:

        tree = ast.parse(
            expression,
            mode="eval"
        )

        result = evaluate(
            tree.body
        )

        return str(result)

    except Exception as error:

        return f"Calculation error: {error}"


# ============================================================
# 6. WEB SEARCH TOOL
# ============================================================

def web_search(query):

    try:

        print(
            "\n[AGENT] Web Search tool selected"
        )

        print(
            "[TOOL] Search query:",
            query
        )

        response = tavily.search(
            query=query,
            search_depth="basic",
            max_results=5
        )

        results = response.get(
            "results",
            []
        )

        if not results:

            return "No search results found."

        formatted_results = []

        for result in results:

            title = result.get(
                "title",
                ""
            )

            content = result.get(
                "content",
                ""
            )

            url = result.get(
                "url",
                ""
            )

            formatted_results.append(
                f"Title: {title}\n"
                f"Content: {content}\n"
                f"URL: {url}"
            )

        final_results = "\n\n".join(
            formatted_results
        )

        print(
            "[TOOL] Web search completed."
        )

        return final_results

    except Exception as error:

        return f"Web search error: {error}"


# ============================================================
# 7. LOCAL API TOOL
# ============================================================

def local_api(query):

    try:

        print(
            "\n[AGENT] Local API tool selected"
        )

        print(
            "[TOOL] API query:",
            query
        )

        query = query.lower().strip()


        # ====================================================
        # ATTENDANCE PERCENTAGE
        # ====================================================

        if query in [
            "attendance percentage",
            "attendance_percentage",
            "attendance"
        ]:

            total_days = MY_DATA[
                "total_working_days"
            ]

            attended_days = MY_DATA[
                "days_attended"
            ]

            percentage = (
                attended_days / total_days
            ) * 100

            result = {
                "total_working_days":
                    total_days,

                "days_attended":
                    attended_days,

                "attendance_percentage":
                    round(
                        percentage,
                        2
                    )
            }


        # ====================================================
        # ABSENT DAYS
        # ====================================================

        elif query in [
            "absent days",
            "days absent",
            "days_absent"
        ]:

            total_days = MY_DATA[
                "total_working_days"
            ]

            attended_days = MY_DATA[
                "days_attended"
            ]

            absent_days = (
                total_days - attended_days
            )

            result = {
                "total_working_days":
                    total_days,

                "days_attended":
                    attended_days,

                "days_absent":
                    absent_days
            }


        # ====================================================
        # TOTAL WORKING DAYS
        # ====================================================

        elif query in [
            "total working days",
            "total_working_days",
            "working days"
        ]:

            result = {
                "total_working_days":
                    MY_DATA[
                        "total_working_days"
                    ]
            }


        # ====================================================
        # DAYS ATTENDED
        # ====================================================

        elif query in [
            "days attended",
            "days_attended",
            "attended days"
        ]:

            result = {
                "days_attended":
                    MY_DATA[
                        "days_attended"
                    ]
            }


        # ====================================================
        # PYTHON MARKS
        # ====================================================

        elif query in [
            "python",
            "python marks",
            "python mark",
            "subject 1",
            "subject_1"
        ]:

            result = MY_DATA[
                "subject_1"
            ]


        # ====================================================
        # DBMS MARKS
        # ====================================================

        elif query in [
            "database",
            "database marks",
            "database management systems",
            "database management systems marks",
            "dbms",
            "dbms marks",
            "subject 2",
            "subject_2"
        ]:

            result = MY_DATA[
                "subject_2"
            ]


        # ====================================================
        # OPERATING SYSTEMS MARKS
        # ====================================================

        elif query in [
            "operating systems",
            "operating system",
            "operating systems marks",
            "operating system marks",
            "os",
            "os marks",
            "subject 3",
            "subject_3"
        ]:

            result = MY_DATA[
                "subject_3"
            ]


        # ====================================================
        # COMPUTER NETWORKS MARKS
        # ====================================================

        elif query in [
            "computer networks",
            "computer network",
            "computer networks marks",
            "computer network marks",
            "networks",
            "network marks",
            "subject 4",
            "subject_4"
        ]:

            result = MY_DATA[
                "subject_4"
            ]


        # ====================================================
        # ARTIFICIAL INTELLIGENCE MARKS
        # ====================================================

        elif query in [
            "artificial intelligence",
            "artificial intelligence marks",
            "ai",
            "ai marks",
            "subject 5",
            "subject_5"
        ]:

            result = MY_DATA[
                "subject_5"
            ]


        # ====================================================
        # ALL MARKS
        # ====================================================

        elif query in [
            "all marks",
            "all subjects",
            "marks",
            "subject marks",
            "all subject marks"
        ]:

            result = {
                "subject_1":
                    MY_DATA["subject_1"],

                "subject_2":
                    MY_DATA["subject_2"],

                "subject_3":
                    MY_DATA["subject_3"],

                "subject_4":
                    MY_DATA["subject_4"],

                "subject_5":
                    MY_DATA["subject_5"]
            }


        # ====================================================
        # TOTAL MARKS
        # ====================================================

        elif query in [
            "total marks",
            "marks total",
            "total mark",
            "total"
        ]:

            total_marks = (

                MY_DATA["subject_1"]["marks"]

                + MY_DATA["subject_2"]["marks"]

                + MY_DATA["subject_3"]["marks"]

                + MY_DATA["subject_4"]["marks"]

                + MY_DATA["subject_5"]["marks"]
            )

            result = {
                "total_marks":
                    total_marks,

                "maximum_marks":
                    500
            }


        # ====================================================
        # AVERAGE MARKS
        # ====================================================

        elif query in [
            "average",
            "average marks",
            "average mark",
            "marks average"
        ]:

            total_marks = (

                MY_DATA["subject_1"]["marks"]

                + MY_DATA["subject_2"]["marks"]

                + MY_DATA["subject_3"]["marks"]

                + MY_DATA["subject_4"]["marks"]

                + MY_DATA["subject_5"]["marks"]
            )

            average = total_marks / 5

            result = {
                "total_marks":
                    total_marks,

                "average_marks":
                    round(
                        average,
                        2
                    )
            }


        # ====================================================
        # MARKS PERCENTAGE
        # ====================================================

        elif query in [
            "marks percentage",
            "mark percentage",
            "marks_percentage",
            "percentage",
            "percentage marks"
        ]:

            total_marks = (

                MY_DATA["subject_1"]["marks"]

                + MY_DATA["subject_2"]["marks"]

                + MY_DATA["subject_3"]["marks"]

                + MY_DATA["subject_4"]["marks"]

                + MY_DATA["subject_5"]["marks"]
            )

            percentage = (
                total_marks / 500
            ) * 100

            result = {
                "total_marks":
                    total_marks,

                "maximum_marks":
                    500,

                "marks_percentage":
                    round(
                        percentage,
                        2
                    )
            }


        # ====================================================
        # COLLEGE NAME
        # ====================================================

        elif query in [
            "college",
            "college name",
            "my college",
            "my college name",
            "college_name"
        ]:

            result = {
                "college_name":
                    MY_DATA["college_name"]
            }


        # ====================================================
        # STUDENT NAME
        # ====================================================

        elif query in [
            "name",
            "my name",
            "student name"
        ]:

            result = {
                "name":
                    MY_DATA["name"]
            }


        # ====================================================
        # COURSE
        # ====================================================

        elif query in [
            "course",
            "my course"
        ]:

            result = {
                "course":
                    MY_DATA["course"]
            }


        # ====================================================
        # YEAR
        # ====================================================

        elif query in [
            "year",
            "course year",
            "study year"
        ]:

            result = {
                "year":
                    MY_DATA["year"]
            }


        # ====================================================
        # SKILL
        # ====================================================

        elif query in [
            "skill",
            "my skill",
            "skills"
        ]:

            result = {
                "skill":
                    MY_DATA["skill"]
            }


        # ====================================================
        # PROJECT
        # ====================================================

        elif query in [
            "project",
            "my project"
        ]:

            result = {
                "project":
                    MY_DATA["project"]
            }


        # ====================================================
        # INTEREST
        # ====================================================

        elif query in [
            "interest",
            "my interest",
            "interests"
        ]:

            result = {
                "interest":
                    MY_DATA["interest"]
            }


        # ====================================================
        # UNKNOWN QUERY
        # ====================================================

        else:

            result = {
                "error":
                    f"Unknown API query: {query}"
            }


        print(
            "[TOOL] API result:",
            result
        )

        return json.dumps(
            result
        )

    except Exception as error:

        return f"Local API error: {error}"


# ============================================================
# 8. TOOL DEFINITIONS
# ============================================================

tools = [

    # ========================================================
    # CALCULATOR
    # ========================================================

    {
        "type": "function",

        "function": {

            "name": "calculate",

            "description": (
                "Calculate mathematical expressions. "
                "Use this tool whenever the user asks "
                "for a mathematical calculation."
            ),

            "parameters": {

                "type": "object",

                "properties": {

                    "expression": {

                        "type": "string",

                        "description": (
                            "A mathematical expression such as "
                            "8 + 10, 25 * 48, "
                            "(20 + 10) / 5, or 2 ** 10."
                        )
                    }
                },

                "required": [
                    "expression"
                ]
            }
        }
    },


    # ========================================================
    # WEB SEARCH
    # ========================================================

    {
        "type": "function",

        "function": {

            "name": "web_search",

            "description": (
                "Search the internet for information. "
                "Use this tool for current information, "
                "latest news, recent events, people, "
                "companies, products, websites, or "
                "information that may have changed."
            ),

            "parameters": {

                "type": "object",

                "properties": {

                    "query": {

                        "type": "string",

                        "description": (
                            "The query to search on the internet."
                        )
                    }
                },

                "required": [
                    "query"
                ]
            }
        }
    },


    # ========================================================
    # LOCAL API
    # ========================================================

    {
        "type": "function",

        "function": {

            "name": "local_api",

            "description": (
                "Access the student's private college data. "
                "Use this tool for college name, attendance, "
                "marks, student information, total marks, "
                "average marks, and marks percentage."
            ),

            "parameters": {

                "type": "object",

                "properties": {

                    "query": {

                        "type": "string",

                        "description": (
                            "The student's data to retrieve. "
                            "Examples: college name, name, course, "
                            "year, attendance percentage, "
                            "days attended, absent days, "
                            "Python marks, DBMS marks, "
                            "Operating Systems marks, "
                            "Computer Networks marks, "
                            "AI marks, all marks, total marks, "
                            "average marks, marks percentage."
                        )
                    }
                },

                "required": [
                    "query"
                ]
            }
        }
    }
]


# ============================================================
# 9. SYSTEM PROMPT
# ============================================================

SYSTEM_PROMPT = """

You are an Agentic AI assistant with three tools:

1. Calculator
2. Web Search
3. Local API


============================================================
CALCULATOR
============================================================

Use the calculator tool for mathematical calculations.

Examples:

25 * 48
100 / 5
(20 + 10) * 3


============================================================
WEB SEARCH
============================================================

Use web_search for information from the internet.

Use it for:

- Latest news
- Current information
- Recent events
- Companies
- People
- Products
- Websites
- Information that can change


============================================================
LOCAL API
============================================================

Use local_api for the student's private college data.

The Local API contains:

- Student name
- College name
- Course
- Year
- Skill
- Project
- Interest
- Total working days
- Days attended
- Attendance percentage
- Absent days
- Five subject marks
- Total marks
- Average marks
- Marks percentage


============================================================
COLLEGE NAME
============================================================

If the user asks:

"What is my college name?"

Use:

local_api

query:

college name


============================================================
ATTENDANCE
============================================================

If the user asks:

"What is my attendance percentage?"

Use:

local_api

query:

attendance percentage


If the user asks:

"How many days have I attended?"

Use:

local_api

query:

days attended


If the user asks:

"How many days was I absent?"

Use:

local_api

query:

absent days


============================================================
SUBJECT MARKS
============================================================

If the user asks about Python marks:

Use local_api

query:

Python marks


If the user asks about DBMS marks:

Use local_api

query:

DBMS marks


If the user asks about Operating Systems marks:

Use local_api

query:

Operating Systems marks


If the user asks about Computer Networks marks:

Use local_api

query:

Computer Networks marks


If the user asks about Artificial Intelligence marks:

Use local_api

query:

AI marks


============================================================
MARKS SUMMARY
============================================================

If the user asks:

"What are all my marks?"

Use:

local_api

query:

all marks


If the user asks:

"What is my total mark?"

Use:

local_api

query:

total marks


If the user asks:

"What is my average mark?"

Use:

local_api

query:

average marks


If the user asks:

"What is my marks percentage?"

Use:

local_api

query:

marks percentage


============================================================
IMPORTANT TOOL RULES
============================================================

Choose the correct tool based on the user's request.

Do not use Web Search for private student data.

Do not use Web Search for simple calculations.

Do not use Calculator when the answer is available
from the Local API.

Use Calculator for mathematical calculations.

Use Web Search for internet information.

Use Local API for student data.

After a tool gives its result, use that result
to create the final answer.

Never invent a tool result.
"""


# ============================================================
# 10. EXECUTE TOOL
# ============================================================

def execute_tool(tool_call):

    function_name = tool_call.function.name

    arguments = tool_call.function.arguments

    # Qwen may return a dictionary
    # or a JSON string
    if isinstance(arguments, str):

        arguments = json.loads(
            arguments
        )


    # ========================================================
    # CALCULATOR
    # ========================================================

    if function_name == "calculate":

        expression = arguments[
            "expression"
        ]

        print(
            "\n[AGENT] Calculator tool selected"
        )

        print(
            "[TOOL] Expression:",
            expression
        )

        result = calculate(
            expression
        )

        print(
            "[TOOL] Result:",
            result
        )

        return result


    # ========================================================
    # WEB SEARCH
    # ========================================================

    if function_name == "web_search":

        query = arguments[
            "query"
        ]

        return web_search(
            query
        )


    # ========================================================
    # LOCAL API
    # ========================================================

    if function_name == "local_api":

        query = arguments[
            "query"
        ]

        return local_api(
            query
        )


    return "Unknown tool."


# ============================================================
# 11. AGENT LOOP
# ============================================================

def run_agent(user_input):

    messages = [

        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },

        {
            "role": "user",
            "content": user_input
        }
    ]


    while True:

        response = ollama.chat(

            model=MODEL,

            messages=messages,

            tools=tools
        )


        assistant_message = response[
            "message"
        ]


        # Save assistant response
        messages.append(
            assistant_message
        )


        # Check if Qwen wants a tool
        tool_calls = assistant_message.get(
            "tool_calls"
        )


        # No tool call
        if not tool_calls:

            return assistant_message[
                "content"
            ]


        # Execute requested tools
        for tool_call in tool_calls:

            result = execute_tool(
                tool_call
            )


            # Send tool result back to Qwen
            messages.append(
                {
                    "role": "tool",
                    "content": result
                }
            )


# ============================================================
# 12. MAIN PROGRAM
# ============================================================

def main():

    # Start Local API
    api_server = start_local_api()


    print("=" * 65)

    print(
        "                 AGENTIC AI ASSISTANT"
    )

    print("=" * 65)

    print()

    print(
        "LLM:",
        MODEL
    )

    print()

    print("Tools:")

    print("  [1] Calculator")

    print("  [2] Web Search")

    print("  [3] Local API")

    print()

    print(
        "Local API:",
        "http://127.0.0.1:8000/api/data"
    )

    print()

    print(
        "Type 'exit' to stop."
    )

    print()


    try:

        while True:

            user_input = input(
                "You: "
            )


            # Exit
            if user_input.lower().strip() == "exit":

                print(
                    "\nAgent: Goodbye!"
                )

                break


            # Empty input
            if not user_input.strip():

                continue


            try:

                answer = run_agent(
                    user_input
                )

                print(
                    "\nAgent:",
                    answer
                )

                print()


            except Exception as error:

                print(
                    "\nERROR:",
                    error
                )

                print()

    finally:

        api_server.shutdown()


# ============================================================
# 13. START AGENT
# ============================================================

if __name__ == "__main__":

    main()