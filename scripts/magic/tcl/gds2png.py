import pya

view = pya.LayoutView()
view.load_layout(gdsfile)

view.load_layer_props(layer_props)

view.set_config("text-visible", "false")

view.max_hier()
view.zoom_fit()

view.save_image(output, 3000, 3000)
