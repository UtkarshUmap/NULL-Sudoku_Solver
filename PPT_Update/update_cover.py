"""Update the cover slide of the supplied organs presentation."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

FOLDER = Path(__file__).resolve().parent
SOURCE = FOLDER / "Antarindriye_Internal_Organs (2).pptx"
OUTPUT = FOLDER / "Antarindriye_Senior_Pay_Scale_Training_Updated.pptx"

NAVY = RGBColor(23, 55, 87)
GOLD = RGBColor(255, 209, 102)
WHITE = RGBColor(255, 255, 255)


def set_paragraph(paragraph, value, *, size, color, bold=False):
    paragraph.text = ""
    paragraph.space_before = Pt(0)
    paragraph.space_after = Pt(3)
    paragraph.alignment = PP_ALIGN.LEFT
    run = paragraph.add_run()
    run.text = value
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = "Noto Sans Devanagari"


def main():
    presentation = Presentation(SOURCE)
    slide = presentation.slides[0]

    # Add a restrained training label in the open space above the title.
    label = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(0.7), Inches(0.61), Inches(4.05), Inches(0.48),
    )
    label.fill.solid()
    label.fill.fore_color.rgb = GOLD
    label.line.fill.background()
    label.text_frame.clear()
    label.text_frame.margin_left = Inches(0.12)
    label.text_frame.margin_right = Inches(0.12)
    label.text_frame.margin_top = 0
    label.text_frame.margin_bottom = 0
    label.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    paragraph = label.text_frame.paragraphs[0]
    paragraph.alignment = PP_ALIGN.CENTER
    run = paragraph.add_run()
    run.text = "वरिष्ठ वेतनश्रेणी प्रशिक्षण"
    run.font.name = "Noto Sans Devanagari"
    run.font.size = Pt(16)
    run.font.bold = True
    run.font.color.rgb = NAVY

    topic_line = next(shape for shape in slide.shapes if shape.name == "sub_en")
    topic_line.text_frame.clear()
    topic_paragraph = topic_line.text_frame.paragraphs[0]
    topic_paragraph.alignment = PP_ALIGN.LEFT
    topic_run = topic_paragraph.add_run()
    topic_run.text = "प्रशिक्षण विषय · Internal Organs"
    topic_run.font.name = "Noto Sans Devanagari"
    topic_run.font.size = Pt(27)
    topic_run.font.bold = True
    topic_run.font.color.rgb = GOLD

    # Use explicit labels so the presenter and school details are unambiguous.
    presenter = next(shape for shape in slide.shapes if shape.name == "presenter")
    frame = presenter.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = Inches(0)
    frame.margin_right = Inches(0.04)
    frame.margin_top = Inches(0)
    frame.margin_bottom = Inches(0)
    frame.vertical_anchor = MSO_ANCHOR.TOP

    set_paragraph(
        frame.paragraphs[0],
        "प्रशिक्षणार्थी शिक्षिका : प्रमोदिनी होळे",
        size=17,
        color=GOLD,
        bold=True,
    )
    school = frame.add_paragraph()
    set_paragraph(
        school,
        "जिल्हा परिषद प्राथमिक शाळा करंजकल्ला",
        size=16,
        color=WHITE,
    )
    taluka = frame.add_paragraph()
    set_paragraph(taluka, "तालुका : कळंब", size=16, color=WHITE)

    # Keep the school and taluka details together and aligned with the cover text.
    presenter.left = Inches(0.7)
    presenter.top = Inches(5.88)
    presenter.width = Inches(6.45)
    presenter.height = Inches(1.13)

    presentation.core_properties.title = "अंतरिंद्रिये — वरिष्ठ वेतनश्रेणी प्रशिक्षण"
    presentation.core_properties.subject = "प्रशिक्षणार्थी शिक्षिका: प्रमोदिनी होळे"
    presentation.save(OUTPUT)
    print(f"Saved updated presentation: {OUTPUT}")


if __name__ == "__main__":
    main()
