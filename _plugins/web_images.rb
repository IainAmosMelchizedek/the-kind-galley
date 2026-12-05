module WebImages
  def web_image(input)
    input.sub(%r{\A/images/}, "/images/web/") + ".webp"
  end
end

Liquid::Template.register_filter(WebImages)

module RecipeIngredients
  def flatten_ingredients(groups)
    Array(groups).flat_map { |group| Array(group["ingredients"]) }
  end
end

Liquid::Template.register_filter(RecipeIngredients)

Jekyll::Hooks.register :site, :post_write do |site|
  script = File.join(site.source, "scripts", "build_web_images.py")
  abort "Web image generation failed" unless system("python3", script, site.source, site.dest)
end
