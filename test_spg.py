from spg import App, Label

app = App("fade test")
w = Label("box", size=(200, 200), pos=(160, 80))
w.bg_color = (80, 160, 255)
w.bake()
app.add(w)

w._alpha = 0                      # start invisible so fade_in has room
w.animator.fade_in(duration=1.0)  # widget itself fades in — no black box
app.wait(2.0, lambda: w.animator.fade_out(duration=1.0))
app.run()