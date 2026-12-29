// PS5: PlayStation button marks inside a line of overlay text.
// \001 cross, \002 circle, \003 square, \004 triangle. Drawn as shapes: the fonts do not carry them.
#pragma once

#include <imgui.h>

#include <cfloat>
#include <string>

inline bool PsMark(char c) { return c >= '\001' && c <= '\004'; }

// Draws the line (or only measures it, when dl is null) and returns its width in pixels.
inline float PsLine(ImDrawList* dl, ImFont* font, float px, ImVec2 pos, ImU32 color, const std::string& text) {
  float x = pos.x;
  const char* at = text.c_str();
  const char* const end = at + text.size();
  while (at < end) {
    const char* stop = at;
    while (stop < end && !PsMark(*stop)) ++stop;
    if (stop > at) {
      if (dl) dl->AddText(font, px, ImVec2(x, pos.y), color, at, stop);
      x += font->CalcTextSizeA(px, FLT_MAX, 0.0f, at, stop).x;
    }
    if (stop == end) break;
    const float r = px * 0.58f, k = r * 0.48f, line = px * 0.11f;
    if (dl) {
      const ImVec2 c(x + r + 1.0f, pos.y + px * 0.52f);
      dl->AddCircleFilled(c, r, IM_COL32(28, 28, 34, 255));
      dl->AddCircle(c, r, IM_COL32(150, 150, 160, 255), 0, 1.0f);
      if (*stop == '\001') {
        const ImU32 blue = IM_COL32(124, 178, 232, 255);
        dl->AddLine(ImVec2(c.x - k, c.y - k), ImVec2(c.x + k, c.y + k), blue, line);
        dl->AddLine(ImVec2(c.x - k, c.y + k), ImVec2(c.x + k, c.y - k), blue, line);
      } else if (*stop == '\002') {
        dl->AddCircle(c, k * 1.15f, IM_COL32(255, 102, 102, 255), 0, line);
      } else if (*stop == '\003') {
        dl->AddRect(ImVec2(c.x - k, c.y - k), ImVec2(c.x + k, c.y + k), IM_COL32(232, 130, 214, 255), 0.0f, 0, line);
      } else {
        dl->AddTriangle(ImVec2(c.x, c.y - k * 1.25f), ImVec2(c.x + k * 1.15f, c.y + k * 0.8f),
                        ImVec2(c.x - k * 1.15f, c.y + k * 0.8f), IM_COL32(64, 226, 160, 255), line);
      }
    }
    x += 2.0f * r + 2.0f;
    at = stop + 1;
  }
  return x - pos.x;
}

inline float PsWidth(ImFont* font, float px, const std::string& text) {
  return PsLine(nullptr, font, px, ImVec2(0, 0), 0, text);
}

inline void PsText(ImDrawList* dl, ImFont* font, float px, ImVec2 pos, ImU32 color, const std::string& text) {
  PsLine(dl, font, px, pos, color, text);
}
