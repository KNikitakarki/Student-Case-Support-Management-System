from playwright.sync_api import expect

from app.commands import DEMO_PASSWORD

AMY = "amy.student@example.com"
BEN = "ben.student@example.com"
SAM = "sam.staff@example.com"


def log_in(page, server, email):
    page.goto(f"{server}/login")
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password").fill(DEMO_PASSWORD)
    page.get_by_role("button", name="Log in").click()


def test_student_sends_a_request_and_sees_it_in_their_list(page, server):
    # collect any browser error, for example a file blocked by our security headers
    errors = []

    def keep_errors(message):
        if message.type == "error":
            errors.append(message.text)

    page.on("console", keep_errors)

    log_in(page, server, AMY)
    expect(page.get_by_role("heading", name="My support requests")).to_be_visible()

    page.get_by_role("navigation").get_by_role("link", name="Ask for support").click()
    expect(page.get_by_text("This service is not for emergencies.")).to_be_visible()
    page.get_by_label("What do you need help with?").select_option("Academic")
    page.get_by_label("Tell us what is happening").fill(
        "My laptop broke and I lost my essay the day before the deadline.")
    page.get_by_role("button", name="Send request").click()

    expect(page.get_by_role("alert")).to_contain_text("Your request has been sent")
    expect(page.get_by_text("My laptop broke")).to_be_visible()

    page.get_by_role("navigation").get_by_role("link", name="My requests").click()
    new_row = page.get_by_role("row").filter(has_text="Academic")
    expect(new_row).to_contain_text("New")
    assert errors == []


def test_student_reply_reaches_the_staff_member(page, server):
    log_in(page, server, BEN)
    expect(page.get_by_text("Staff need more information from you")).to_be_visible()
    page.get_by_role("link", name="#4").click()
    expect(page.get_by_text("Could you send a copy of your diagnosis letter?")).to_be_visible()

    page.get_by_label("Your message").fill("I have handed my diagnosis letter in at the office.")
    page.get_by_role("button", name="Send reply").click()
    expect(page.get_by_role("alert")).to_contain_text("Your reply has been sent")
    expect(page.get_by_role("heading", level=1)).to_contain_text("In Progress")

    page.get_by_role("button", name="Log out").click()
    log_in(page, server, SAM)
    page.get_by_role("link", name="#4").click()
    expect(page.get_by_text("I have handed my diagnosis letter in")).to_be_visible()


def test_student_cannot_open_another_students_request(page, server):
    log_in(page, server, AMY)
    # request 4 belongs to Ben
    page.goto(f"{server}/student/cases/4")
    expect(page.get_by_text("We couldn't find that page.")).to_be_visible()
    expect(page.get_by_text("diagnosis letter")).to_have_count(0)
