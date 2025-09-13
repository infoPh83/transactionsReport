from panda_importer import CSV_TYPE_MAPPING



class myCategories:
    def __init__(self, categoryList=None):
        self._categoryList = []

class categoryAssociation:
    def __init__(self, bankType=None, bankCatName=None, associationType=None):
        self._bankType = bankType
        self._bankCatName = bankCatName
        self._associationType = associationType

    # Properties for bankType
    @property
    def bankType(self):
        return self._bankType

    @bankType.setter
    def bankType(self, value):
        self._bankType = value

    # Properties for bankCatName
    @property
    def bankCatName(self):
        return self._bankCatName

    @bankCatName.setter
    def bankCatName(self, value):
        self._bankCatName = value

    # Properties for associationType
    @property
    def associationType(self):
        return self._associationType

    @associationType.setter
    def associationType(self, value):
        self._associationType = value

class userCategory:
    def __init__(self, userCategoryName=None):
        self._userCategoryName = userCategoryName
        self._associationsList = []
        for key in CSV_TYPE_MAPPING:
            assoc = categoryAssociation()
            assoc.bankType = key
            assoc.bankCatName = ""
            assoc.associationType = 0 # Default association type
            self.add_association(assoc)

    # Properties for userCategoryName
    @property
    def userCategoryName(self):
        return self._userCategoryName

    @userCategoryName.setter
    def userCategoryName(self, value):
        self._userCategoryName = value

    # Property for associationsList (read-only)
    @property
    def associationsList(self):
        return self._associationsList

    # Method to add a categoryAssociation to the list
    def add_association(self, association):
        """
        Add or update a categoryAssociation object in the list.
        Keeps the list sorted by bankType.

        :param association: The categoryAssociation object to add or update.
        :return: 0 for errors, 1 for added, 2 for updated.
        """
        # Check if the input is a valid categoryAssociation object
        if not isinstance(association, categoryAssociation):
            return 0  # Error: Invalid input

        # Check if all fields in the association are not None
        if (association.bankType is None or
            association.bankCatName is None or
            association.associationType is None):
            return 0  # Error: Incomplete association

        # Check if an association with the same bankType already exists
        for index, existing_assoc in enumerate(self._associationsList):
            if existing_assoc.bankType == association.bankType:
                # Update the existing association
                self._associationsList[index] = association
                # Keep the list sorted by bankType
                self._associationsList.sort(key=lambda x: x.bankType)
                return 2  # Updated

        # If the association doesn't exist, add it
        self._associationsList.append(association)
        # Keep the list sorted by bankType
        self._associationsList.sort(key=lambda x: x.bankType)
        return 1  # Added
        
def example():
    # Create a userCategory object
    user_cat = userCategory("Groceries")

    # Create a categoryAssociation object
    assoc1 = categoryAssociation()
    assoc1.bankType = 1
    assoc1.bankCatName = "Supermarket1"
    assoc1.associationType = 1

    assoc2 = categoryAssociation()
    assoc2.bankType = 2
    assoc2.bankCatName = "Supermarket2"
    assoc2.associationType = 2

    assoc3 = categoryAssociation()
    assoc3.bankType = 3
    assoc3.bankCatName = "Supermarket3"
    assoc3.associationType = 3

    # Add the categoryAssociation to the userCategory
    user_cat.add_association(assoc3)
    user_cat.add_association(assoc1)
    user_cat.add_association(assoc2)
    user_cat.add_association(assoc1)

    user_cat2 = userCategory("Eating Out")


    # Retrieve and print details
    print(f"User Category Name: {user_cat.userCategoryName}")
    for assoc in user_cat.associationsList:
        print(f"Bank Type: {assoc.bankType}, "
            f"Bank Category Name: {assoc.bankCatName}, "
            f"Association Type: {assoc.associationType}")
        
    print(f"User Category Name: {user_cat2.userCategoryName}")
    for assoc in user_cat2.associationsList:
        print(f"Bank Type: {assoc.bankType}, "
            f"Bank Category Name: {assoc.bankCatName}, "
            f"Association Type: {assoc.associationType}")
        
def main():
    example()

# Add this at the end of your file
if __name__ == "__main__":
    main()