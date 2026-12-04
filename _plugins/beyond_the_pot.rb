module BeyondThePot
  class Generator < Jekyll::Generator
    safe true
    priority :normal

    def generate(site)
      recipes = site.collections.fetch("recipes").docs
      return unless recipes.any? do |recipe|
        Array(recipe.data["collections"]).include?("Beyond the Pot")
      end

      page = Jekyll::PageWithoutAFile.new(
        site, site.source, "collections/beyond-the-pot", "index.html"
      )
      page.data["layout"] = "collection"
      page.data["title"] = "Beyond the Pot"
      page.data["collection_name"] = "Beyond the Pot"
      page.data["permalink"] = "/collections/beyond-the-pot/"
      page.content = '<p class="intro">Recipes that leave the pot behind.</p>'
      site.pages << page
    end
  end
end
