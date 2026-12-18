import pygame


class Button:
    font: pygame.Font | None = None

    def __init__(
        self,
        pos: tuple[int, int],
        size: tuple[int, int],
        color: tuple[int, int, int, int],
        enabled: bool = True,
        txt: str | None = None,
    ) -> None:

        self.color = color
        self.text = txt
        self.pos  = pos
        self.size = size
        self.enabled = enabled
    def draw(self, window: pygame.Surface):
        """Takes a pygame surface and blits a button onto it and returning it"""
        button_rect = pygame.Rect(
            self.pos[0], self.pos[1],
            self.size[0], self.size[1]
        )
        pygame.draw.rect(window, self.color, button_rect, 0, 5)

        if not self.text or Button.font is None:
            return

        button_text: pygame.Surface = Button.font.render(self.text, True, (255, 255, 255))

        # centers the text before blitting
        centered_rect: pygame.Rect = button_text.get_rect(center=button_rect.center)
        window.blit(source=button_text, dest=(centered_rect[0], centered_rect[1]))

    def is_hovering(self, pos: tuple[int, int], rect: pygame.Rect | None = None) -> bool:
        """Check whether `pos` lies within `rect` (or the padded button rect), e.g., to confirm a button click."""
        if rect is not None:
            return rect.collidepoint(pos)

        button_rect: pygame.Rect = pygame.Rect(
            self.pos[0], self.pos[1],
            self.size[0], self.size[1]
        )

        return button_rect.collidepoint(pos)
