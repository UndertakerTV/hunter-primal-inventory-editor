"""
Interactive QGraphicsView with zoom, pan, and smooth anti-aliased rendering.
"""
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QPainter, QWheelEvent
from PyQt6.QtWidgets import QGraphicsView

class CanvasView(QGraphicsView):
    def __init__(self, scene, parent=None):
        super().__init__(scene, parent)

        # Rendering options
        self.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        self.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        self.setFrameShape(QGraphicsView.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

    def drawBackground(self, painter: QPainter, rect: QRectF):
        # Forward to scene's drawBackground to render tactical panels and grid
        if self.scene():
            self.scene().drawBackground(painter, rect)
        else:
            painter.fillRect(rect, QColor(13, 15, 18))

        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)

        # Panning state
        self._is_panning = False
        self._pan_start_pos = QPointF(0, 0)
        self.current_zoom = 1.0

    def fit_scene_in_view(self):
        """Scale view to fit the 1024x545 canvas nicely inside available window area."""
        if self.scene():
            self.fitInView(self.scene().sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)
            self.current_zoom = self.transform().m11()

    def wheelEvent(self, event: QWheelEvent):
        """Zoom with Ctrl + Wheel."""
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            zoom_in_factor = 1.15
            zoom_out_factor = 1.0 / zoom_in_factor

            if event.angleDelta().y() > 0:
                zoom_factor = zoom_in_factor
            else:
                zoom_factor = zoom_out_factor

            new_zoom = self.current_zoom * zoom_factor
            if 0.5 <= new_zoom <= 3.0:
                self.scale(zoom_factor, zoom_factor)
                self.current_zoom = new_zoom
            event.accept()
        else:
            scene_pos = self.mapToScene(event.position().toPoint())
            sc = self.scene()
            if sc and hasattr(sc, "handle_wheel_scroll"):
                if sc.handle_wheel_scroll(scene_pos, event.angleDelta().y()):
                    event.accept()
                    return
            super().wheelEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.MiddleButton:
            self._is_panning = True
            self._pan_start_pos = event.position()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._is_panning:
            delta = event.position() - self._pan_start_pos
            self._pan_start_pos = event.position()
            self.horizontalScrollBar().setValue(int(self.horizontalScrollBar().value() - delta.x()))
            self.verticalScrollBar().setValue(int(self.verticalScrollBar().value() - delta.y()))
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.MiddleButton:
            self._is_panning = False
            self.setCursor(Qt.CursorShape.ArrowCursor)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.MiddleButton:
            self.fit_scene_in_view()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)
